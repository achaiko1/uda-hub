# Hybrid Retrieval Benchmark

## Configuration

- Knowledge base: 14 support articles
- Embedding model: all-MiniLM-L6-v2
- Embedding dimensions: 384
- Lexical retrieval: BM25
- Semantic retrieval: Cosine similarity
- Ranking: Weighted Reciprocal Rank Fusion
- Lexical weight: 1.0
- Semantic weight: 2.0
- Minimum semantic similarity: 0.30
- Index cache: LRU, maximum 8 accounts

## Preliminary Retrieval Accuracy

| Method | Correct top-ranked results | Accuracy |
|---|---:|---:|
| Equal-weight RRF | 6/7 | 85.7% |
| Weighted RRF | 7/7 | 100% |

The relevance filter also successfully rejected one out-of-domain query.

## Performance

| Metric | Result |
|---|---:|
| Cold retrieval | 1036.26 ms |
| Average warm retrieval | 17.41 ms |
| Cold-to-warm speedup | 59.51x |
| Latency reduction | 98.32% |
| Cache hits | 4 |
| Cache misses | 1 |
| External API cost for retrieval | $0 |

## Limitations

The retrieval evaluation uses a small development dataset that was also used to tune ranking weights and the relevance threshold. Results are not representative of general production accuracy.

Cold retrieval includes model initialization and index construction. Warm retrieval reuses the cached model and document index.

The latency benchmark excludes LLM response generation.