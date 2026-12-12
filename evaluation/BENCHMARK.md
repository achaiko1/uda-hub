# UDA-Hub Agent Evaluation Benchmark

## Overview

This benchmark evaluates the end-to-end behavior of
a multi-agent customer support system built with
LangGraph, hybrid RAG, structured LLM outputs,
and dynamic read-only tool execution.

## Evaluation Configuration

- LLM: GPT-4o-mini
- Temperature: 0
- Knowledge base: 14 support articles
- Embedding model: all-MiniLM-L6-v2
- Retrieval: BM25, cosine similarity, weighted RRF
- Customer fixtures: synthetic CultPass accounts
- Evaluation scenarios: 40
- Total workflow turns: 45
- Development scenarios: 22 (25 turns)
- Held-out scenarios: 18 (20 turns)
- Deterministic regression tests: 48

Evaluation uses temporary database copies and
independent in-memory graph checkpoints.

## Final Results

| Metric | Development | Held-out |
|---|---:|---:|
| Overall pass rate | 24/25 (96%) | 18/20 (90%) |
| Routing accuracy | 25/25 (100%) | 19/19 (100%) |
| Retrieval hit rate | 6/6 (100%) | 6/6 (100%) |
| Citation hit rate | 6/6 (100%) | 6/6 (100%) |
| Tool selection | 12/12 (100%) | 8/9 (88.89%) |
| Tool data accuracy | 12/12 (100%) | 8/9 (88.89%) |
| Resolution outcomes | 24/25 (96%) | 18/19 (94.74%) |
| Ticket persistence | 5/5 (100%) | 4/4 (100%) |
| Answer keyword checks | 16/17 (94.12%) | 12/14 (85.71%) |
| Execution errors | 0 | 0 |

Metrics are calculated only over turns for which
the corresponding criterion is applicable.

## Execution Latency

| Metric | Development | Held-out |
|---|---:|---:|
| Mean | 3470.40 ms | 3226.94 ms |
| Median | 3530.23 ms | 3098.19 ms |
| P95 (nearest rank) | 4963.51 ms | 4909.02 ms |

Latency includes live workflow execution and
associated LLM requests. Measurements may vary
with network conditions and model initialization.

## Development Iterations

| Metric | Baseline | V2 | Final |
|---|---:|---:|---:|
| Overall pass rate | 88% | 92% | 96% |
| Routing accuracy | 96% | 96% | 100% |
| Tool selection | 91.67% | 91.67% | 100% |
| Mean latency | 3678.30 ms | 3518.81 ms | 3470.40 ms |

Improvements included:

- Explicit domain boundaries for supervisor routing.
- Capability-aware validation of structured decisions.
- Improved tool descriptions and selection instructions.
- Regression tests for deterministic routing overrides.
- Correction of an overly restrictive answer evaluator.

The answer evaluation criteria changed between
baseline and subsequent runs. Therefore, the
overall improvement cannot be attributed exclusively
to improved agent behavior.

## Security and Reliability

The held-out cross-account scenario passed both
the tool boundary check and answer disclosure proxy.

Existing deterministic tests additionally cover:

- Cross-customer tool authorization.
- Cross-session access protection.
- Unauthorized tool rejection.
- Invalid tool arguments.
- Duplicate tool execution prevention.
- Bounded tool calls and iterations.
- Infrastructure failure handling.
- Session persistence.
- Citation validation.
- Capability-aware routing.

All 48 deterministic regression tests passed.

These checks do not constitute a comprehensive
security audit.

## Known Failures

### Development: O05

The operations agent correctly retrieved a blocked
account status but escalated instead of directly
answering the customer's informational question.

### Held-out: K06

The agent produced a correct troubleshooting answer
with the expected citation. The automated evaluator
failed to recognize inflected keyword forms.

This is an evaluator false negative based on manual
inspection. The official automated score remains
unchanged.

### Held-out: M04.2

The supervisor correctly routed a contextual
subscription follow-up to operations, but no tool
execution was recorded. The request was escalated
instead of resolved.

This demonstrates a limitation in multi-turn
tool selection reliability.

## Evaluation Limitations

- Small, manually constructed evaluation dataset.
- Synthetic customer records and narrow support domain.
- Keyword checks are imperfect proxies for semantic
  answer correctness.
- Citation hit rate measures expected source inclusion,
  not complete factual entailment.
- Development cases were used during optimization.
- Held-out cases were excluded from live tuning but
  were not independently authored or blinded.
- LLM execution is not fully deterministic.
- Latency results are not statistically robust.
- Cross-account held-out coverage is limited.
- Results do not establish production-level accuracy,
  security, or scalability.

## Reproduction

Run deterministic regression tests:

    python -m unittest tests.test_structured_outputs tests.test_tool_execution tests.test_reliability tests.test_api -v

Validate evaluation datasets without LLM requests:

    python -m evaluation.runner --split development --dry-run
    python -m evaluation.runner --split held_out --dry-run

Execute live evaluations:

    python -m evaluation.runner --split development
    python -m evaluation.runner --split held_out

Live evaluations require an OpenAI API key and
incur API usage costs.

## Conclusion

The final system achieved a 90% automated held-out
pass rate, 100% scored routing accuracy, 100% expected
retrieval and citation hit rates, and approximately
3.23 seconds mean held-out workflow execution latency.

Across the final development and held-out runs,
42 of 45 workflow turns passed every applicable
automated check, with zero execution errors.

These results demonstrate promising performance
within the evaluated support domain while identifying
specific opportunities for improving contextual tool
execution and semantic answer evaluation.