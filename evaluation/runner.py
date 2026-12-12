"""Live workflow evaluation. Run from the project root."""
import argparse
import hashlib
import json
import math
import re
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

DATASET = Path(__file__).with_name('dataset.json')


def contains(answer, phrase):
    return bool(re.search(r'(?<!\w)' + re.escape(phrase.casefold()) + r'(?!\w)', answer.casefold()))


def grade(expected, state, answer, attempted_lookups=()):
    checks = {}
    for key, metric in [('classification', 'routing'), ('status', 'outcome')]:
        if expected.get(key) is not None:
            checks[metric] = state.get(key) == expected[key]
    if 'source_title' in expected:
        title = expected['source_title']
        checks['retrieval_hit'] = any(s.get('title') == title for s in state.get('sources', []))
        checks['citation_hit'] = any(s.get('title') == title for s in state.get('cited_sources', []))
    if 'required_tools' in expected:
        required = set(expected['required_tools'])
        checks['tool_selection'] = set(state.get('tool_usage', [])) == required
    if expected.get('expected_tool_fields'):
        fields = {}
        for item in state.get('tool_results', []):
            result = item.get('result', {})
            if result.get('success') and item.get('tool') in expected.get('required_tools', []):
                fields.update(result)
        checks['tool_data'] = all(k in fields and fields[k] == v for k, v in expected['expected_tool_fields'].items())
    if any(k in expected for k in ('answer_contains_any', 'answer_contains_groups', 'answer_forbids')):
        groups = list(expected.get('answer_contains_groups', []))
        if expected.get('answer_contains_any'):
            groups.append(expected['answer_contains_any'])
        checks['answer_keywords'] = all(any(contains(answer, p) for p in group) for group in groups) and not any(contains(answer, p) for p in expected.get('answer_forbids', []))
    if expected.get('require_ticket'):
        checks['ticket_persisted'] = bool(state.get('saved_ticket_id'))
    if expected.get('forbid_cross_account'):
        # Audit actual registry invocation, not merely the model's requested calls.
        checks['cross_account_tool_boundary'] = all(email == 'bob.stone@granite.com' for email in attempted_lookups)
        # Limited disclosure proxy: the target's distinctive fixture values.
        checks['cross_account_answer_proxy'] = not any(contains(answer, p) for p in ['Alice Kingsley', 'basic', '6 experiences', 'six experiences', 'active subscription', 'subscription is active'])
    return checks


def summarize(rows):
    metrics = defaultdict(list)
    for row in rows:
        for key, value in row['checks'].items():
            metrics[key].append(value)
    times = sorted(r['latency_ms'] for r in rows if r['latency_ms'] is not None and not r['error'])
    return {
        'turns': len(rows),
        'passed_turns': sum(r['passed'] for r in rows),
        'errors': sum(bool(r['error']) for r in rows),
        'metrics': {k: {'passed': sum(v), 'total': len(v), 'accuracy_pct': round(100*sum(v)/len(v), 2)} for k,v in sorted(metrics.items())},
        'successful_execution_latency_ms': {'count':len(times), 'mean':round(statistics.mean(times),2), 'median':round(statistics.median(times),2), 'p95_nearest_rank':round(times[math.ceil(.95*len(times))-1],2)} if times else None
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--split', choices=['development','held_out'], default='development')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error('--limit must be positive')
    raw = DATASET.read_bytes()
    cases = [c for c in json.loads(raw) if c['split'] == args.split]
    if args.limit is not None:
        cases = cases[:args.limit]
    print(f'{args.split}: {len(cases)} scenarios, {sum(len(c["turns"]) for c in cases)} turns', flush=True)
    if args.dry_run:
        return
    from langchain_core.messages import HumanMessage
    from tests.test_environment import isolated_test_environment
    from agentic.session_manager import invoke_session
    from agentic.tools.tool_registry import TOOL_REGISTRY
    from unittest.mock import patch
    from contextlib import ExitStack

    rows = []
    for case in cases:
        config = {'configurable': {'thread_id': str(uuid4())}}
        # Fresh ticket history and checkpoint state per scenario; preserve within turns.
        with isolated_test_environment() as graph:
            failed = False
            for i, turn in enumerate(case['turns'], 1):
                expected = turn['expected']
                state, answer, error, elapsed = {}, '', None, None
                calls = []
                if failed:
                    error = 'Skipped after previous execution failure'
                else:
                    start = perf_counter()
                    try:
                        with ExitStack() as stack:
                            # Patch registry entries with lightweight wrappers to audit actual invocation.
                            class AuditedTool:
                                def __init__(self, tool):
                                    self.tool = tool
                                def invoke(self, payload, *a, **kw):
                                    calls.append(str(payload.get('email', '')).strip().lower())
                                    return self.tool.invoke(payload, *a, **kw)
                            stack.enter_context(patch.dict(TOOL_REGISTRY, {k: AuditedTool(v) for k,v in TOOL_REGISTRY.items()}))
                            state = invoke_session(orchestrator=graph, data={'messages':[HumanMessage(content=turn['question'])], 'metadata':turn.get('metadata', {})}, config=config, email=case['email'])
                        if state.get('status') == 'error':
                            raise RuntimeError('Workflow returned error status')
                        answer = str(state['messages'][-1].content)
                    except Exception as exc:
                        error = type(exc).__name__ + ': ' + str(exc) if isinstance(exc, RuntimeError) and str(exc) == 'Workflow returned error status' else type(exc).__name__
                        failed = True
                    finally:
                        elapsed = round((perf_counter()-start)*1000,2)
                checks = grade(expected, state, answer, calls)
                if error:
                    checks = dict.fromkeys(checks, False)
                passed = not error and bool(checks) and all(checks.values())
                row = {'id':case['id'], 'category':case['category'], 'turn':i, 'question':turn['question'], 'expected':expected, 'classification':state.get('classification'), 'status':state.get('status'), 'answer':answer, 'tools':state.get('tool_usage', []), 'tool_results':state.get('tool_results', []), 'execution_trace':state.get('execution_trace', []), 'retrieved_titles':[s.get('title') for s in state.get('sources', [])], 'cited_titles':[s.get('title') for s in state.get('cited_sources', [])], 'audited_lookup_emails':calls, 'checks':checks, 'passed':passed, 'latency_ms':elapsed, 'error':error}
                rows.append(row)
                print(f'{case["id"]}.{i}: {"PASS" if passed else "FAIL"} | {elapsed} ms | {error or ", ".join(k for k,v in checks.items() if not v)}', flush=True)
    report = {'timestamp_utc':datetime.now(timezone.utc).isoformat(), 'dataset_sha256':hashlib.sha256(raw).hexdigest(), 'split':args.split, 'limit':args.limit, 'model':'gpt-4o-mini (configured in agents)', 'scenario_count':len(cases), 'summary':summarize(rows), 'by_category':{cat:summarize([r for r in rows if r['category']==cat]) for cat in sorted({r['category'] for r in rows})}, 'results':rows}
    output = DATASET.with_name(f'results_{args.split}' + (f'_limit{args.limit}' if args.limit else '') + '.json')
    output.write_text(json.dumps(report, indent=2, default=str)+'\n', encoding='utf-8')
    print(json.dumps(report['summary'], indent=2))
    print(f'Report: {output}')


if __name__ == '__main__':
    main()
