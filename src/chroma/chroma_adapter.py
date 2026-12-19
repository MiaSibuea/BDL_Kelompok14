"""Adapter Chroma sesuai kontrak antarmuka kelompok."""
import time
import chromadb
from config import DIM, BATCH, TOP_K, HNSW_M, EF_CONSTRUCT, EF_SEARCH


class ChromaAdapter:
    name = "chroma"

    def __init__(self, host="localhost", port=8000):
        self.c = chromadb.HttpClient(host=host, port=port)
        self.col_name = "bench"
        self.col = None

    def reset(self):
        """Hapus lalu buat ulang collection (kondisi awal tiap pengulangan)."""
        try:
            self.c.delete_collection(self.col_name)
        except Exception:
            pass  # collection belum ada
        self.col = self.c.create_collection(
            name=self.col_name,
            configuration={
                "hnsw": {
                    "space": "cosine",
                    "max_neighbors": HNSW_M,
                    "ef_construction": EF_CONSTRUCT,
                    "ef_search": EF_SEARCH,
                }
            },
        )

    def insert(self, ids, emb, labels, texts):
        """Bulk insert per batch."""
        step = min(BATCH, self.c.get_max_batch_size())
        for i in range(0, len(ids), step):
            j = min(i + step, len(ids))
            self.col.add(
                ids=[str(int(ids[k])) for k in range(i, j)],
                embeddings=emb[i:j].tolist(),
                metadatas=[{"label": int(labels[k])} for k in range(i, j)],
                documents=[str(texts[k]) for k in range(i, j)],
            )

    def wait_ready(self):
        """Chroma single-node mengindeks secara sinkron saat add(); tidak ada
        status 'green' seperti Qdrant. Di sini hanya memastikan data terbaca."""
        t0 = time.time()
        last = -1
        while True:
            n = self.col.count()
            if n == last:
                break
            last = n
            time.sleep(0.5)
        return time.time() - t0

    def read(self, i):
        """Read by key."""
        return self.col.get(ids=[str(int(i))], include=["metadatas", "documents"])

    def filter_q(self, vec, label):
        """Top-k dengan filter metadata (label)."""
        r = self.col.query(
            query_embeddings=[vec.tolist()],
            n_results=TOP_K,
            where={"label": int(label)},
        )
        return [int(x) for x in r["ids"][0]]

    def update(self, i, label):
        """Update metadata satu record."""
        self.col.update(ids=[str(int(i))], metadatas=[{"label": int(label)}])

    def search(self, vec):
        """Similarity search top-k, mengembalikan daftar id."""
        r = self.col.query(query_embeddings=[vec.tolist()], n_results=TOP_K)
        return [int(x) for x in r["ids"][0]]