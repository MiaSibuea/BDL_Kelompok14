"""Olah hasil mentah benchmark menjadi tabel mean ± SD dan grafik.

Pemakaian (dari folder utama proyek):
  python src/analyze.py              # bahasa Indonesia (untuk laporan)
  python src/analyze.py --lang en    # bahasa Inggris (untuk paper)

Masukan : results/<db>_benchmark.csv  (dibuat oleh src/benchmark.py, satu file per basis data,
          satu baris per pengulangan)
Keluaran: results/summary.csv      (mean, SD, jumlah pengulangan per metrik)
          results/summary.md       (tabel mean ± SD siap tempel ke laporan)
          results/charts/*.png     (grafik)
"""
import argparse
import csv
import glob
import json
import os
import sys
import textwrap

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Warna mengikuti entitas (bukan urutan): slot 1 biru = Qdrant, slot 2 oranye = Chroma.
COLORS = {"qdrant": "#257de0", "chroma": "#f47230"}
NAMES = {"qdrant": "Qdrant", "chroma": "Chroma"}
INK, INK2, GRID, SURFACE = "#191919", "#666666", "#e5e5e5", "#ffffff"
OPS = ["read", "filter", "search", "update"]

TXT = {
    "id": {
        "op": {"insert": "Insert massal", "read": "Read by key", "filter": "Query filter",
               "search": "Similarity search", "update": "Update"},
        "mean_ms": "Latensi rata-rata (ms)", "p95_ms": "Latensi p95 (ms)", "p99_ms": "Latensi p99 (ms)",
        "thr_ops": "Throughput (operasi/detik)", "ins_total": "Waktu insert total (detik)",
        "ins_thr": "Throughput insert (record/detik)", "ins_wait": "Waktu tunggu indeks (detik)",
        "recall": "Recall@{k}", "mem": "Memori (MiB)", "disk": "Ukuran disk (MB)",
        "metric": "Metrik", "unit": "Satuan", "title_lat": "Latensi per operasi (rata-rata ± SD)",
        "title_thr": "Throughput per operasi (rata-rata ± SD)",
        "title_ins": "Insert massal (rata-rata ± SD)", "title_rec": "Akurasi pencarian (rata-rata ± SD)",
        "title_res": "Penggunaan sumber daya setelah insert (rata-rata ± SD)",
        "warn": "PERINGATAN: ini bukan hasil resmi", "runs": "pengulangan", "data": "data",
    },
    "en": {
        "op": {"insert": "Bulk insert", "read": "Read by key", "filter": "Filtered query",
               "search": "Similarity search", "update": "Update"},
        "mean_ms": "Mean latency (ms)", "p95_ms": "p95 latency (ms)", "p99_ms": "p99 latency (ms)",
        "thr_ops": "Throughput (operations/s)", "ins_total": "Total insert time (s)",
        "ins_thr": "Insert throughput (records/s)", "ins_wait": "Index wait time (s)",
        "recall": "Recall@{k}", "mem": "Memory (MiB)", "disk": "Disk size (MB)",
        "metric": "Metric", "unit": "Unit", "title_lat": "Latency per operation (mean ± SD)",
        "title_thr": "Throughput per operation (mean ± SD)",
        "title_ins": "Bulk insert (mean ± SD)", "title_rec": "Search accuracy (mean ± SD)",
        "title_res": "Resource usage after insert (mean ± SD)",
        "warn": "WARNING: not an official result", "runs": "runs", "data": "data",
    },
}


def load_raw(res_dir):
    """Baca results/<db>_benchmark.csv -> {db: {"runs": [baris...], ...}}."""
    docs = {}
    for path in sorted(glob.glob(os.path.join(res_dir, "*_benchmark.csv"))):
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            continue
        runs = [{k: (float(v) if v not in ("", None) else None) for k, v in r.items() if k != "db"} for r in rows]
        db = rows[0]["db"]
        docs[db] = {"runs": runs, "n_records": int(runs[0]["n_records"]), "repeats": len(runs),
                    "data_source": "csv"}
    return docs


def stat(values):
    v = [x for x in values if x is not None]
    if not v:
        return None
    return {"mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0, "n": len(v)}


def collect(docs, k):
    """Kumpulkan semua metrik: {kunci: {db: stat}} beserta satuannya."""
    spec = [("insert_total_s", "s", "insert_time_s"),
            ("insert_throughput_rec_s", "rec/s", "insert_rps")]
    for op in OPS:
        for m in ("mean", "p50", "p95", "p99"):
            spec.append((f"{op}_{m}_ms", "ms", f"{op}_{m}_ms"))
    spec += [("search_throughput_ops_s", "ops/s", "search_qps"),
             ("search_recall_at_k", "", f"recall@{k}")]
    # Memori/disk hanya ada bila benchmark.py mencatatnya (kolom opsional).
    spec += [("memory_mib", "MiB", "mem_mib"), ("disk_mb", "MB", "disk_mb")]
    out = {}
    for key, unit, col in spec:
        out[key] = {"unit": unit, "by_db": {}}
        for db, d in docs.items():
            s_ = stat([run.get(col) for run in d["runs"]])
            if s_:
                out[key]["by_db"][db] = s_
    return out


def fmt(s, unit):
    if s is None:
        return "-"
    digits = 3 if unit == "" else (0 if unit in ("rec/s", "ops/s", "MiB", "MB") else 2)
    return f"{s['mean']:.{digits}f} ± {s['sd']:.{digits}f}"


def write_tables(metrics, docs, out_dir, tx, k):
    dbs = [d for d in ("qdrant", "chroma") if d in docs]
    with open(os.path.join(out_dir, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "unit"] + [f"{d}_{c}" for d in dbs for c in ("mean", "sd", "n")])
        for key, m in metrics.items():
            row = [key, m["unit"]]
            for d in dbs:
                s = m["by_db"].get(d)
                row += [f"{s['mean']:.6g}", f"{s['sd']:.6g}", s["n"]] if s else ["", "", ""]
            w.writerow(row)

    def label(key):
        if key.startswith("insert_"):
            return {"insert_total_s": tx["ins_total"], "insert_throughput_rec_s": tx["ins_thr"]}[key]
        if key == "search_throughput_ops_s":
            return f"{tx['op']['search']}: {tx['thr_ops']}"
        if key == "search_recall_at_k":
            return tx["recall"].format(k=k)
        if key == "memory_mib":
            return tx["mem"]
        if key == "disk_mb":
            return tx["disk"]
        op, rest = key.split("_", 1)
        nice = {"mean_ms": tx["mean_ms"], "p95_ms": tx["p95_ms"], "p99_ms": tx["p99_ms"], "p50_ms": "p50 (ms)"}[rest]
        return f"{tx['op'][op]}: {nice}"

    lines = [f"| {tx['metric']} | " + " | ".join(NAMES[d] for d in dbs) + " |",
             "|---|" + "---|" * len(dbs)]
    for key, m in metrics.items():
        if m["by_db"]:
            lines.append(f"| {label(key)} | " + " | ".join(fmt(m["by_db"].get(d), m["unit"]) for d in dbs) + " |")
    with open(os.path.join(out_dir, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def style_axes(ax):
    ax.set_facecolor(SURFACE)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK2, length=0, labelsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def grouped_bar(ax, cats, metrics, key_fn, dbs, ylabel, ylim=None, digits=1):
    """Batang berkelompok: satu kelompok per kategori, satu batang per basis data."""
    x = np.arange(len(cats))
    width = 0.34
    style_axes(ax)
    top = 0.0
    for i, db in enumerate(dbs):
        means, sds = [], []
        for c in cats:
            s = metrics[key_fn(c)]["by_db"].get(db)
            means.append(s["mean"] if s else np.nan)
            sds.append(s["sd"] if s else 0.0)
        pos = x + (i - (len(dbs) - 1) / 2) * (width + 0.04)
        ax.bar(pos, means, width, color=COLORS[db], edgecolor=SURFACE, linewidth=2, label=NAMES[db], zorder=2)
        ax.errorbar(pos, means, yerr=sds, fmt="none", ecolor="#444444", elinewidth=1, capsize=3, zorder=3)
        for px, m, sd in zip(pos, means, sds):
            if not np.isnan(m):
                ax.annotate(f"{m:.{digits}f}", (px, m + sd), textcoords="offset points", xytext=(0, 3),
                            ha="center", va="bottom", fontsize=8.5, color=INK)
                top = max(top, m + sd)
    ax.set_xticks(x)
    ax.set_xticklabels(cats if isinstance(cats[0], str) else [str(c) for c in cats])
    ax.set_ylabel(ylabel, color=INK2, fontsize=9)
    ax.set_ylim(*(ylim if ylim else (0, top * 1.18 if top > 0 else 1)))


def new_fig(n_panels, width_per=5.2, height=3.9):
    fig, axes = plt.subplots(1, n_panels, figsize=(width_per * n_panels, height), facecolor=SURFACE)
    return fig, (axes if n_panels > 1 else [axes])


def finish(fig, axes, title, path, dbs, footnote=None):
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=INK, fontweight="bold")
    fig.legend(handles, labels, loc="upper right", ncol=len(dbs), frameon=False, fontsize=9,
               labelcolor=INK, bbox_to_anchor=(0.99, 0.99))
    bottom = 0.0
    if footnote:
        wrapped = textwrap.fill(footnote, width=max(30, int(fig.get_figwidth() * 13)))
        n_lines = wrapped.count("\n") + 1
        fig.text(0.01, 0.01, wrapped, fontsize=8, color=INK2, ha="left", va="bottom")
        bottom = (0.012 + 0.032 * n_lines) * (3.9 / fig.get_figheight())
    fig.tight_layout(rect=(0, bottom, 1, 0.93))
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)


def make_charts(metrics, docs, out_dir, tx, k, foot):
    dbs = [d for d in ("qdrant", "chroma") if d in docs]
    ops_lbl = [tx["op"][o] for o in OPS]
    cdir = os.path.join(out_dir, "charts")
    os.makedirs(cdir, exist_ok=True)

    def ops_chart(fname, title, panels):
        fig, axes = new_fig(len(panels))
        for ax, (suffix, ylabel, digits) in zip(axes, panels):
            grouped_bar(ax, ops_lbl, metrics, lambda c: f"{OPS[ops_lbl.index(c)]}_{suffix}", dbs, ylabel, digits=digits)
        finish(fig, axes, title, os.path.join(cdir, fname), dbs, foot)

    ops_chart("latency.png", tx["title_lat"], [("mean_ms", tx["mean_ms"], 1), ("p95_ms", tx["p95_ms"], 1)])
    fig, axes = new_fig(1, width_per=3.8)
    grouped_bar(axes[0], [tx["op"]["search"]], metrics, lambda c: "search_throughput_ops_s", dbs, tx["thr_ops"], digits=0)
    finish(fig, axes, tx["title_thr"], os.path.join(cdir, "throughput.png"), dbs, foot)

    fig, axes = new_fig(2, width_per=3.6)
    for ax, (key, ylabel, digits) in zip(axes, [("insert_total_s", tx["ins_total"], 1), ("insert_throughput_rec_s", tx["ins_thr"], 0)]):
        grouped_bar(ax, [tx["op"]["insert"]], metrics, lambda c, key=key: key, dbs, ylabel, digits=digits)
    finish(fig, axes, tx["title_ins"], os.path.join(cdir, "insert.png"), dbs, foot)

    fig, axes = new_fig(1, width_per=3.8)
    grouped_bar(axes[0], [tx["recall"].format(k=k)], metrics, lambda c: "search_recall_at_k", dbs, "recall", ylim=(0, 1.1), digits=3)
    finish(fig, axes, tx["title_rec"], os.path.join(cdir, "recall.png"), dbs, foot)

    res = [(k_, l_) for k_, l_ in [("memory_mib", tx["mem"]), ("disk_mb", tx["disk"])] if metrics[k_]["by_db"]]
    if res:
        fig, axes = new_fig(len(res), width_per=3.6)
        for ax, (key, ylabel) in zip(axes, res):
            grouped_bar(ax, [ylabel.split(" (")[0]], metrics, lambda c, key=key: key, dbs, ylabel, digits=0)
        finish(fig, axes, tx["title_res"], os.path.join(cdir, "resources.png"), dbs, foot)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", choices=["id", "en"], default="id")
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "results"))
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "results"))
    args = ap.parse_args()
    tx = TXT[args.lang]

    docs = load_raw(args.raw_dir)
    if not docs:
        sys.exit(f"Tidak ada file *_benchmark.csv di {args.raw_dir}. Jalankan src/benchmark.py dulu.")
    os.makedirs(args.out_dir, exist_ok=True)
    k = 10  # TOP_K di config.py

    warnings = []
    for db, d in docs.items():
        if d["n_records"] < 100_000 or len(d["runs"]) < 3:
            warnings.append(f"{NAMES.get(db, db)}: n={d['n_records']}, {tx['runs']}={len(d['runs'])}")
        rec = [r.get(f"recall@{k}") for r in d["runs"]]
        if any(x is not None and x < 0.5 for x in rec):
            print(f"PERINGATAN: recall@{k} {NAMES.get(db, db)} sangat rendah {rec}; hasil kemungkinan salah, periksa adapter/data.")
    foot = (tx["warn"] + " (" + "; ".join(warnings) + ")") if warnings else None
    if len({d["n_records"] for d in docs.values()}) > 1:
        print("PERINGATAN: jumlah record berbeda antar basis data, perbandingan tidak adil.")
    for w in warnings:
        print(f"PERINGATAN: {w} -> bukan hasil resmi (resmi: dataset asli, 100.000 record, >= 3 pengulangan)")

    metrics = collect(docs, k)
    write_tables(metrics, docs, args.out_dir, tx, k)
    make_charts(metrics, docs, args.out_dir, tx, k, foot)
    print("Selesai. Lihat:", os.path.join(args.out_dir, "summary.csv"), "| summary.md | charts/*.png")


if __name__ == "__main__":
    main()