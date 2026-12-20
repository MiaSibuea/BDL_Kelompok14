"""Tes cepat adapter Qdrant dengan dataset kecil (5.000 record)."""
import numpy as np
from config import TOP_K
from qdrant.qdrant_adapter import QdrantAdapter

d = np.load("data/dataset.npz", allow_pickle=True)
emb, labels, texts = d["emb"][:5000], d["labels"][:5000], d["texts"][:5000]
ids = np.arange(len(emb))

db = QdrantAdapter()
db.reset()
db.insert(ids, emb, labels, texts)
db.wait_ready()
print("insert OK")

print("read     :", len(db.read(10)), "record")
print("filter   :", len(db.filter_q(emb[0], labels[0])), "hasil")
db.update(10, 2)
print("update OK")

# similarity search + recall terhadap pencarian eksak (brute-force)
q = emb[:50]
gt = np.argsort(-(q @ emb.T), axis=1)[:, :TOP_K]
rec = [len(set(db.search(q[k])) & set(gt[k].tolist())) / TOP_K for k in range(50)]
print("recall@%d : %.3f" % (TOP_K, np.mean(rec)))
