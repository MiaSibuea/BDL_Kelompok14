import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from chroma_adapter import ChromaAdapter

N = 5000
rng = np.random.default_rng(42)
emb = rng.normal(size=(N, 384)).astype("float32")
emb /= np.linalg.norm(emb, axis=1, keepdims=True)
ids = np.arange(N); labels = rng.integers(0, 4, N)
texts = [f"teks {i}" for i in range(N)]

a = ChromaAdapter()
a.reset()
t = time.time(); a.insert(ids, emb, labels, texts); print("insert (s):", round(time.time() - t, 2))
print("wait_ready (s):", round(a.wait_ready(), 2))
print("read:", a.read(7)["metadatas"])
f = a.filter_q(emb[3], 2); print("filter labels:", [int(labels[i]) for i in f])
a.update(3, 1); print("after update:", a.read(3)["metadatas"])
rec = [len(set(np.argsort(-(emb @ emb[q]))[:10].tolist()) & set(a.search(emb[q]))) / 10 for q in range(50)]
print("recall@10:", round(float(np.mean(rec)), 3))