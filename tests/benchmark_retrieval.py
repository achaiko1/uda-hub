from time import perf_counter

from agentic.tools.knowledge_tools import (
    retrieve_knowledge,
    get_retriever,
    invalidate_retrieval_cache
)


invalidate_retrieval_cache()

queries = [
    "How do I reset my password?",
    "I forgot my login credentials",
    "How can I pause my membership?",
    "The app keeps closing by itself",
    "I was billed twice"
]

times = []

for i, query in enumerate(queries):
    start = perf_counter()

    result = retrieve_knowledge(query)

    elapsed = perf_counter() - start
    times.append(elapsed)

    print(f"\nQuery: {query}")
    print(f"Article: {result.get('title')}")
    print(f"Latency: {elapsed * 1000:.2f} ms")
    print(f"Cache: {'Cold' if i == 0 else 'Warm'}")


average_warm = sum(times[1:]) / len(times[1:])

print("\n--- BENCHMARK RESULTS ---")
print(f"Cold retrieval: {times[0] * 1000:.2f} ms")
print(f"Average warm retrieval: {average_warm * 1000:.2f} ms")
print(f"Speedup: {times[0] / average_warm:.2f}x")
print(f"Cache statistics: {get_retriever.cache_info()}")
