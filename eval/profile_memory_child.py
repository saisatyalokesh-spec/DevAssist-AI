from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import psutil

model_name = sys.argv[1]
process = psutil.Process()
rss_before_import = process.memory_info().rss

from fastembed import TextEmbedding

started = time.perf_counter()
model = TextEmbedding(model_name=model_name)
rss_after_load = process.memory_info().rss
cold_start = time.perf_counter() - started

for index in range(20):
    next(model.embed([f"memory profiling query {index} for 401 API timeout"]))
rss_after_queries = process.memory_info().rss

cache_root = Path.home() / ".cache" / "fastembed_cache"
if not cache_root.exists():
    cache_root = Path.home() / "AppData" / "Local" / "Temp" / "fastembed_cache"
needle = "bge-large" if "large" in model_name else "bge-small" if "small" in model_name else "unknown"
download_size = 0
for path in cache_root.rglob("*") if cache_root.exists() else []:
    if needle in str(path).lower() and path.is_file():
        download_size += path.stat().st_size

print(json.dumps({
    "model": model_name,
    "rss_before_import_mb": rss_before_import / (1024 * 1024),
    "rss_after_load_mb": rss_after_load / (1024 * 1024),
    "rss_after_20_queries_mb": rss_after_queries / (1024 * 1024),
    "cold_start_seconds": cold_start,
    "download_size_mb": download_size / (1024 * 1024),
}))
