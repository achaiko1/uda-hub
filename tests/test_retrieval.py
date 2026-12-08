import json
from pathlib import Path

from agentic.tools.hybrid_retrieval import HybridRetriever


ROOT = Path(__file__).resolve().parents[1]

path = ROOT / "data/external/cultpass_articles.jsonl"

documents = [
    json.loads(line)
    for line in path.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

retriever = HybridRetriever(documents)

queries = [
    "I forgot my login credentials",
    "The app keeps closing by itself",
    "I was billed twice",
    "How do I change my personal details?",
    "There are no spots left for the concert",
    "I want to temporarily stop my membership",
    "My payment did not go through",
    "Explain quantum mechanics"
]

for query in queries:
    results = retriever.search(query, top_k=1)

    if not results:
        print(f"\nQuery: {query}")
        print("No relevant articles found")
        continue

    best = results[0]

    print(f"\nQuery: {query}")
    print(f"Article: {best['title']}")
    print(f"Semantic: {best['semantic_score']:.4f}")
    print(f"BM25: {best['keyword_score']:.4f}")
    print(f"Hybrid: {best['hybrid_score']:.4f}")
