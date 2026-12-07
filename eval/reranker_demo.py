from __future__ import annotations

import time

from fastembed.rerank.cross_encoder import TextCrossEncoder


QUERIES = [
    "401 unauthorized API token expired",
    "payment succeeded premium access locked",
    "CSV export file is empty",
]
CHUNKS = [
    "A customer API request returns HTTP 401 Unauthorized.",
    "The Authorization header is missing or malformed.",
    "The API token expired or was revoked.",
    "Payment succeeded but account access was not updated.",
    "A subscription payment was duplicated.",
    "The CSV export contains no rows.",
    "The report export is blank after download.",
    "A password reset email was not received.",
    "The login page rejects valid credentials.",
    "A 403 response means insufficient permissions.",
]


def main():
    reranker = TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2")
    print("reranker_model=Xenova/ms-marco-MiniLM-L-6-v2")

    for query in QUERIES:
        started = time.perf_counter()
        scores = list(reranker.rerank(query, CHUNKS))
        elapsed = (time.perf_counter() - started) * 1000
        original_order = list(range(len(CHUNKS)))
        reranked_order = sorted(original_order, key=lambda index: scores[index], reverse=True)

        print(f"query={query}")
        print(f"latency_ms={elapsed:.2f}")
        print("scores=" + ", ".join(f"{index}:{score:.6f}" for index, score in enumerate(scores)))
        print("original=" + ",".join(str(index) for index in original_order))
        print("reranked=" + ",".join(str(index) for index in reranked_order))


if __name__ == "__main__":
    main()
