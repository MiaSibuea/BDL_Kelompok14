"""Unduh AG News, buat embedding, simpan ke data/dataset.npz.

Pemakaian (dari folder utama proyek):
  python src/prepare_data.py          -> 100.000 record (dataset penuh)
  python src/prepare_data.py 5000     -> 5.000 record (tes kecil)
"""
import sys
import numpy as np
from datasets import load_dataset
from sentence_transformers import SentenceTransformer
from config import N_RECORDS, MODEL_NAME, SEED

n = int(sys.argv[1]) if len(sys.argv) > 1 else N_RECORDS
out = "data/dataset.npz" if n == N_RECORDS else f"data/dataset_{n}.npz"

ds = load_dataset("fancyzhx/ag_news", split="train")

ds = ds.shuffle(seed=SEED).select(range(n))
texts = ds["text"]
labels = np.array(ds["label"], dtype=np.int64)   # 4 kelas, dipakai untuk uji filter

model = SentenceTransformer(MODEL_NAME)
emb = model.encode(texts, batch_size=128, show_progress_bar=True,
                   normalize_embeddings=True).astype("float32")

np.savez_compressed(out, emb=emb, labels=labels,
                    texts=np.array(texts, dtype=object))
print("Selesai:", out, emb.shape)