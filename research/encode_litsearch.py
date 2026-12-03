"""Encode the title and abstract columns of pinned LitSearch shards, resumably."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import local

import numpy as np
import pyarrow.parquet as pq

from research.evaluate_scifact_open_pool import digest
from research.run_contextual_graph import Encoder, MODEL_HASHES


REVISION = "9573fb284a1026c998df47024b888a163f0f0e25"
COUNT = 6
BLOCK = 768


def source_path(folder, index):
    return folder / f"full-{index:05d}-of-{COUNT:05d}.parquet"


def paper_text(row):
    return " ".join((row["title"] or "", row["abstract"] or "")).strip()


def encode_shard(source, cache_dir, model_path, workers):
    payload = pq.read_table(source, columns=["corpusid", "title", "abstract"]).to_pylist()
    ids = np.asarray([row["corpusid"] for row in payload], dtype=np.int64)
    texts = [paper_text(row) for row in payload]
    fingerprint = digest(source)
    ordinals = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    worker = local()

    def encode_block(start):
        indexes = ordinals[start:start + BLOCK]
        checkpoint = cache_dir / f"{source.stem}-{fingerprint[:16]}-{MODEL_HASHES['model.onnx'][:12]}-{start:05}.npz"
        if not checkpoint.exists():
            if not hasattr(worker, "encoder"):
                worker.encoder = Encoder(model_path)
            vectors = worker.encoder.encode([texts[i] for i in indexes])
            tmp = checkpoint.with_suffix(".partial.npz")
            np.savez(tmp, positions=indexes, vectors=vectors)
            tmp.replace(checkpoint)
            print(f"{source.stem} encoded block {start + len(indexes)}/{len(ordinals)}", flush=True)
        with np.load(checkpoint) as saved:
            if saved["positions"].tolist() != indexes:
                raise ValueError(f"Shard positions changed for {checkpoint.name}")
            vectors = saved["vectors"]
        if vectors.shape != (len(indexes), 384) or not np.isfinite(vectors).all():
            raise ValueError(f"Unexpected embedding shape or value in {checkpoint.name}")
        return indexes, vectors

    vectors = np.empty((len(payload), 384), dtype=np.float32)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for indexes, block in pool.map(encode_block, range(0, len(ordinals), BLOCK)):
            vectors[indexes] = block
    output = cache_dir / f"{source.stem}.npz"
    tmp = output.with_suffix(".partial.npz")
    np.savez(tmp, ids=ids, vectors=vectors, source=fingerprint, model_hashes=list(MODEL_HASHES.values()))
    tmp.replace(output)
    print(f"Completed {source.stem}: {len(ids)} papers", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data-dir", "cache-dir", "model"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    for index in range(COUNT):
        encode_shard(source_path(args.data_dir, index), args.cache_dir, args.model, args.workers)
