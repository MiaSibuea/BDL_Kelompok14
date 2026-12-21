"""Adapter Qdrant sesuai kontrak antarmuka kelompok."""
import time
from qdrant_client import QdrantClient
from qdrant_client.models import (
    VectorParams, Distance, HnswConfigDiff, PointStruct, Filter,
    FieldCondition, MatchValue, SearchParams, PayloadSchemaType,
)
from config import DIM, BATCH, TOP_K, HNSW_M, EF_CONSTRUCT, EF_SEARCH


class QdrantAdapter:
    name = "qdrant"

    def __init__(self, host="localhost", port=6333):
        self.c = QdrantClient(host=host, port=port, timeout=120)
        self.col = "bench"

    def reset(self):
        """Hapus lalu buat ulang collection (kondisi awal tiap pengulangan)."""
        if self.c.collection_exists(self.col):
            self.c.delete_collection(self.col)
        self.c.create_collection(
            self.col,
            vectors_config=VectorParams(size=DIM, distance=Distance.COSINE, on_disk=False),
            hnsw_config=HnswConfigDiff(m=HNSW_M, ef_construct=EF_CONSTRUCT, on_disk=False),
        )
        self.c.create_payload_index(self.col, "label", PayloadSchemaType.INTEGER)

    def insert(self, ids, emb, labels, texts):
        """Bulk insert per batch menggunakan upload_points."""
        def gen():
            for k in range(len(ids)):
                yield PointStruct(
                    id=int(ids[k]),
                    vector=emb[k].tolist(),
                    payload={"label": int(labels[k]), "text": str(texts[k])},
                )
        self.c.upload_points(
            collection_name=self.col,
            points=gen(),
            batch_size=BATCH,
            wait=True,
        )

    def wait_ready(self):
        """Tunggu indexing selesai (status collection = green)."""
        while self.c.get_collection(self.col).status.value != "green":
            time.sleep(1)

    def read(self, i):
        """Read by key."""
        return self.c.retrieve(self.col, ids=[int(i)])

    def filter_q(self, vec, label):
        """Top-k dengan filter metadata (label)."""
        return self.c.query_points(
            self.col,
            query=vec.tolist(),
            limit=TOP_K,
            query_filter=Filter(
                must=[FieldCondition(key="label", match=MatchValue(value=int(label)))]
            ),
        ).points

    def update(self, i, label):
        """Update metadata satu record."""
        self.c.set_payload(self.col, payload={"label": int(label)}, points=[int(i)], wait=True)

    def search(self, vec):
        """Similarity search top-k, mengembalikan daftar id."""
        r = self.c.query_points(
            self.col,
            query=vec.tolist(),
            limit=TOP_K,
            search_params=SearchParams(hnsw_ef=EF_SEARCH),
        )
        return [p.id for p in r.points]
