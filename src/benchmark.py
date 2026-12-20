import os
import sys
import time
import numpy as np
import pandas as pd

from config import (
    N_RECORDS, DIM, BATCH, N_READ, N_FILTER, N_UPDATE,
    N_QUERIES, TOP_K, REPEATS, SEED
)


def percentile_stats(lat_ms):
    arr = np.array(lat_ms, dtype=np.float64)
    return {
        "mean_ms": float(np.mean(arr)),
        "p50_ms": float(np.percentile(arr, 50)),
        "p95_ms": float(np.percentile(arr, 95)),
        "p99_ms": float(np.percentile(arr, 99)),
    }


def get_adapter(db_name):
    if db_name == "qdrant":
        from qdrant.qdrant_adapter import QdrantAdapter
        return QdrantAdapter()
    elif db_name == "chroma":
        from chroma.chroma_adapter import ChromaAdapter
        return ChromaAdapter()
    else:
        raise ValueError(f"Database tidak dikenal: {db_name}")


def run_benchmark(db_name="qdrant"):
    print(f"=== MEMULAI BENCHMARK: {db_name.upper()} ===")
    t0 = time.perf_counter()
    print("[1/4] Memuat data/dataset.npz ...")
    d = np.load("data/dataset.npz", allow_pickle=True)
    emb = d["emb"][:N_RECORDS].astype(np.float32)
    labels = d["labels"][:N_RECORDS]
    texts = d["texts"][:N_RECORDS]
    ids = np.arange(len(emb))
    print(f"      OK: {emb.shape} dimuat dalam {time.perf_counter() - t0:.2f}s")

    rng = np.random.default_rng(SEED)
    read_ids = rng.integers(0, len(emb), size=N_READ)
    filter_idx = rng.integers(0, len(emb), size=N_FILTER)
    update_idx = rng.integers(0, len(emb), size=N_UPDATE)
    update_labels = rng.integers(0, 5, size=N_UPDATE)
    query_idx = rng.integers(0, len(emb), size=N_QUERIES)
    q_vecs = emb[query_idx]

    print(f"[2/4] Menghitung ground truth (brute-force) untuk {N_QUERIES} query ...")
    t_gt = time.perf_counter()
    gt = np.argsort(-(q_vecs @ emb.T), axis=1)[:, :TOP_K]
    print(f"      OK dalam {time.perf_counter() - t_gt:.2f}s")

    db = get_adapter(db_name)
    rows = []

    for r in range(1, REPEATS + 1):
        print(f"\n--- Trial {r}/{REPEATS} ---")
        print("  -> Reset collection ...")
        db.reset()

        # 1. Insert
        print(f"  -> Insert {len(emb)} record (batch={BATCH}) ...")
        t_ins = time.perf_counter()
        db.insert(ids, emb, labels, texts)
        db.wait_ready()
        ins_time = time.perf_counter() - t_ins
        ins_tps = len(emb) / ins_time
        print(f"     Selesai: {ins_time:.2f}s ({ins_tps:.1f} rec/s)")

        # 2. Read by key
        print(f"  -> Read {N_READ} record ...")
        lat_read = []
        for idx in read_ids:
            ts = time.perf_counter()
            db.read(int(idx))
            lat_read.append((time.perf_counter() - ts) * 1000)
        s_read = percentile_stats(lat_read)
        print(f"     Mean: {s_read['mean_ms']:.3f} ms | p95: {s_read['p95_ms']:.3f} ms")

        # 3. Filter query
        print(f"  -> Filter query {N_FILTER}x ...")
        lat_filter = []
        for idx in filter_idx:
            ts = time.perf_counter()
            db.filter_q(emb[idx], labels[idx])
            lat_filter.append((time.perf_counter() - ts) * 1000)
        s_filter = percentile_stats(lat_filter)
        print(f"     Mean: {s_filter['mean_ms']:.3f} ms | p95: {s_filter['p95_ms']:.3f} ms")

        # 4. Update metadata
        print(f"  -> Update {N_UPDATE} record ...")
        lat_upd = []
        for idx, new_lbl in zip(update_idx, update_labels):
            ts = time.perf_counter()
            db.update(int(idx), int(new_lbl))
            lat_upd.append((time.perf_counter() - ts) * 1000)
        s_upd = percentile_stats(lat_upd)
        print(f"     Mean: {s_upd['mean_ms']:.3f} ms | p95: {s_upd['p95_ms']:.3f} ms")

        # 5. Similarity search + Recall@K
        print(f"  -> Similarity search {N_QUERIES} query (top-{TOP_K}) ...")
        lat_search = []
        recalls = []
        for k in range(N_QUERIES):
            ts = time.perf_counter()
            res = db.search(q_vecs[k])
            lat_search.append((time.perf_counter() - ts) * 1000)
            recalls.append(len(set(res) & set(gt[k].tolist())) / TOP_K)
        s_search = percentile_stats(lat_search)
        qps = 1000.0 / s_search["mean_ms"] if s_search["mean_ms"] > 0 else 0.0
        recall_mean = float(np.mean(recalls))
        print(f"     Mean: {s_search['mean_ms']:.3f} ms | p95: {s_search['p95_ms']:.3f} ms | QPS: {qps:.1f} | Recall@{TOP_K}: {recall_mean:.4f}")

        rows.append({
            "db": db_name,
            "trial": r,
            "n_records": len(emb),
            "insert_time_s": round(ins_time, 4),
            "insert_rps": round(ins_tps, 2),
            "read_mean_ms": round(s_read["mean_ms"], 4),
            "read_p50_ms": round(s_read["p50_ms"], 4),
            "read_p95_ms": round(s_read["p95_ms"], 4),
            "read_p99_ms": round(s_read["p99_ms"], 4),
            "filter_mean_ms": round(s_filter["mean_ms"], 4),
            "filter_p50_ms": round(s_filter["p50_ms"], 4),
            "filter_p95_ms": round(s_filter["p95_ms"], 4),
            "filter_p99_ms": round(s_filter["p99_ms"], 4),
            "update_mean_ms": round(s_upd["mean_ms"], 4),
            "update_p50_ms": round(s_upd["p50_ms"], 4),
            "update_p95_ms": round(s_upd["p95_ms"], 4),
            "update_p99_ms": round(s_upd["p99_ms"], 4),
            "search_mean_ms": round(s_search["mean_ms"], 4),
            "search_p50_ms": round(s_search["p50_ms"], 4),
            "search_p95_ms": round(s_search["p95_ms"], 4),
            "search_p99_ms": round(s_search["p99_ms"], 4),
            "search_qps": round(qps, 2),
            f"recall@{TOP_K}": round(recall_mean, 4),
        })

    os.makedirs("results", exist_ok=True)
    out_path = f"results/{db_name}_benchmark.csv"
    df = pd.DataFrame(rows)
    df.to_csv(out_path, index=False)
    print(f"\n[SELESAI] Hasil disimpan ke: {out_path}")
    print(df.to_string(index=False))


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "qdrant"
    run_benchmark(target)
