"""Harness benchmark: pengujian yang sama untuk adapter mana pun (qdrant / chroma).

Pemakaian (dari folder utama proyek):
  python src/benchmark.py chroma                                   # dataset penuh, nilai dari config.py
  python src/benchmark.py chroma --random --n 5000 --repeats 1     # tes kecil, data acak
  python src/benchmark.py qdrant --data data/dataset_5000.npz --n 5000 --repeats 1

Operasi yang diukur tiap pengulangan:
  1. bulk insert (+ wait_ready)    2. read by key
  3. query dengan filter (label)   4. similarity search top-k + recall@k vs brute force
  5. update metadata
Hasil mentah disimpan ke results/raw/<nama>_raw.json (ditulis ulang setiap selesai satu pengulangan).
"""
import argparse
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from importlib import metadata

import numpy as np

from config import (N_RECORDS, DIM, BATCH, N_READ, N_FILTER, N_UPDATE, N_QUERIES,
                    TOP_K, REPEATS, SEED, HNSW_M, EF_CONSTRUCT, EF_SEARCH)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# (nama container, folder data di dalam container) untuk mengukur memori dan ukuran disk
CONTAINERS = {"chroma": ("bench_chroma", "/data"),
              "qdrant": ("bench_qdrant", "/qdrant/storage")}
LIB = {"chroma": "chromadb", "qdrant": "qdrant-client"}


def get_adapter(name):
    if name == "chroma":
        from chroma.chroma_adapter import ChromaAdapter
        return ChromaAdapter()
    if name == "qdrant":
        from qdrant.qdrant_adapter import QdrantAdapter
        return QdrantAdapter()
    raise SystemExit(f"Adapter tidak dikenal: {name} (pilih: chroma / qdrant)")


def load_data(path, use_random, n):
    if use_random:
        rng = np.random.default_rng(SEED)
        emb = rng.normal(size=(n, DIM)).astype("float32")
        emb /= np.linalg.norm(emb, axis=1, keepdims=True)
        labels = rng.integers(0, 4, n).astype("int64")
        texts = np.array([f"teks {i}" for i in range(n)], dtype=object)
        return emb, labels, texts
    d = np.load(path, allow_pickle=True)
    emb, labels, texts = d["emb"], d["labels"], d["texts"]
    if n > len(emb):
        raise SystemExit(f"Dataset hanya berisi {len(emb)} record, diminta {n}.")
    return emb[:n], labels[:n], texts[:n]


def ground_truth(emb, qidx, k):
    """Tetangga terdekat sebenarnya (brute force, cosine = dot product karena embedding ternormalisasi)."""
    gt = []
    for s in range(0, len(qidx), 100):
        scores = emb[qidx[s:s + 100]] @ emb.T
        top = np.argpartition(-scores, k - 1, axis=1)[:, :k]
        gt.extend(set(row.tolist()) for row in top)
    return gt


def lat_stats(lat_s, total_s):
    a = np.array(lat_s) * 1000.0
    return {"n": int(len(a)), "mean_ms": float(a.mean()),
            "p95_ms": float(np.percentile(a, 95)), "p99_ms": float(np.percentile(a, 99)),
            "throughput_ops_s": float(len(a) / total_s)}


def timed(fn, items):
    lat = []
    t0 = time.perf_counter()
    for it in items:
        s = time.perf_counter()
        fn(it)
        lat.append(time.perf_counter() - s)
    return lat, time.perf_counter() - t0


def _to_mib(s):
    """'512.3MiB' / '1.2GiB' -> MiB (float)."""
    s = s.strip()
    for unit, mult in (("GiB", 1024.0), ("MiB", 1.0), ("KiB", 1 / 1024.0), ("B", 1 / 1048576.0)):
        if s.endswith(unit):
            return float(s[: -len(unit)]) * mult
    return None


def docker_metrics(name):
    """Memori (docker stats) dan ukuran disk (du di dalam container). None jika docker tidak tersedia."""
    cname, path = CONTAINERS[name]
    out = {"container": cname, "mem_usage_raw": None, "mem_mib": None, "disk_mb": None}
    try:
        r = subprocess.run(["docker", "stats", cname, "--no-stream", "--format", "{{.MemUsage}}"],
                           capture_output=True, text=True, timeout=60)
        raw = r.stdout.strip()
        if raw:
            out["mem_usage_raw"] = raw
            out["mem_mib"] = _to_mib(raw.split("/")[0])
    except Exception:
        pass
    try:
        r = subprocess.run(["docker", "exec", cname, "du", "-sm", path],
                           capture_output=True, text=True, timeout=60)
        if r.stdout.strip():
            out["disk_mb"] = int(r.stdout.split()[0])
    except Exception:
        pass
    return out


def run_once(adapter, name, emb, labels, texts, qidx, gt, rng):
    n = len(emb)
    ids = np.arange(n)
    res = {}

    # 1. bulk insert + tunggu indeks siap
    adapter.reset()
    t = time.perf_counter(); adapter.insert(ids, emb, labels, texts); t_ins = time.perf_counter() - t
    t = time.perf_counter(); adapter.wait_ready(); t_wait = time.perf_counter() - t
    res["insert"] = {"insert_s": t_ins, "wait_ready_s": t_wait, "total_s": t_ins + t_wait,
                     "throughput_rec_s": n / (t_ins + t_wait)}
    res["docker"] = docker_metrics(name)

    # 2. read by key
    rid = rng.integers(0, n, N_READ).tolist()
    lat, tot = timed(adapter.read, rid)
    res["read"] = lat_stats(lat, tot)

    # 3. query dengan filter (label)
    classes = np.unique(labels)
    fq = rng.integers(0, n, N_FILTER).tolist()
    fl = rng.choice(classes, N_FILTER).tolist()
    lat, tot = timed(lambda p: adapter.filter_q(emb[p[0]], p[1]), list(zip(fq, fl)))
    res["filter"] = lat_stats(lat, tot)

    # 4. similarity search top-k + recall (pemanasan 20 query tidak dihitung)
    for q in qidx[:20]:
        adapter.search(emb[q])
    lat, found = [], []
    t0 = time.perf_counter()
    for q in qidx:
        s = time.perf_counter()
        r = adapter.search(emb[q])
        lat.append(time.perf_counter() - s)
        found.append(set(int(x) for x in r))
    tot = time.perf_counter() - t0
    res["search"] = lat_stats(lat, tot)
    res["search"]["recall_at_k"] = float(np.mean([len(f & g) / TOP_K for f, g in zip(found, gt)]))

    # 5. update metadata (terakhir, supaya data uji search/filter tidak berubah)
    uid = rng.integers(0, n, N_UPDATE).tolist()
    ul = rng.choice(classes, N_UPDATE).tolist()
    lat, tot = timed(lambda p: adapter.update(p[0], p[1]), list(zip(uid, ul)))
    res["update"] = lat_stats(lat, tot)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("adapter", choices=["chroma", "qdrant"])
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "dataset.npz"))
    ap.add_argument("--random", action="store_true", help="pakai data acak (untuk tes tanpa dataset)")
    ap.add_argument("--n", type=int, default=N_RECORDS, help="jumlah record (default: N_RECORDS di config)")
    ap.add_argument("--repeats", type=int, default=REPEATS)
    args = ap.parse_args()

    emb, labels, texts = load_data(args.data, args.random, args.n)
    n = len(emb)
    qrng = np.random.default_rng(SEED)
    qidx = qrng.choice(n, min(N_QUERIES, n), replace=False).tolist()
    print(f"Menghitung ground truth brute force untuk {len(qidx)} query ...")
    gt = ground_truth(emb, qidx, TOP_K)

    adapter = get_adapter(args.adapter)
    try:
        lib_ver = metadata.version(LIB[args.adapter])
    except Exception:
        lib_ver = None
    out_path = os.path.join(ROOT, "results", "raw", f"{args.adapter}_raw.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    doc = {
        "adapter": args.adapter, "n_records": n, "repeats": args.repeats,
        "data_source": "random" if args.random else os.path.basename(args.data),
        "params": {"DIM": DIM, "BATCH": BATCH, "TOP_K": TOP_K, "HNSW_M": HNSW_M,
                   "EF_CONSTRUCT": EF_CONSTRUCT, "EF_SEARCH": EF_SEARCH, "SEED": SEED,
                   "N_READ": N_READ, "N_FILTER": N_FILTER, "N_UPDATE": N_UPDATE, "N_QUERIES": len(qidx)},
        "env": {"python": sys.version.split()[0], "platform": platform.platform(), "client_lib": lib_ver},
        "started": datetime.now().isoformat(timespec="seconds"),
        "runs": [],
    }

    for r in range(args.repeats):
        print(f"\n=== {args.adapter}: pengulangan {r + 1}/{args.repeats} ===")
        res = run_once(adapter, args.adapter, emb, labels, texts, qidx, gt, np.random.default_rng(SEED + r))
        doc["runs"].append(res)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2)
        i, d = res["insert"], res["docker"]
        print(f"insert   : {i['total_s']:.2f} s total ({i['throughput_rec_s']:.0f} rec/s)")
        for op in ("read", "filter", "search", "update"):
            s = res[op]
            extra = f", recall@{TOP_K}={s['recall_at_k']:.3f}" if "recall_at_k" in s else ""
            print(f"{op:<9}: mean {s['mean_ms']:.2f} ms, p95 {s['p95_ms']:.2f} ms, "
                  f"p99 {s['p99_ms']:.2f} ms, {s['throughput_ops_s']:.0f} ops/s{extra}")
        print(f"memori   : {d['mem_usage_raw']}, disk: {d['disk_mb']} MB")

    print(f"\nHasil mentah disimpan di {out_path}")


if __name__ == "__main__":
    main()