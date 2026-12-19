# Parameter eksperimen bersama (HARUS sama untuk Qdrant dan Chroma)

N_RECORDS   = 100_000                   # jumlah record (minimal 100.000 sesuai modul)
DIM         = 384                       # dimensi embedding all-MiniLM-L6-v2
MODEL_NAME  = "sentence-transformers/all-MiniLM-L6-v2"

BATCH       = 1_000                     # ukuran batch saat insert
N_READ      = 2_000                     # jumlah operasi read by key
N_FILTER    = 500                       # jumlah query dengan filter
N_UPDATE    = 2_000                     # jumlah operasi update
N_QUERIES   = 500                       # jumlah query similarity search
TOP_K       = 10                        # top-k untuk similarity search
REPEATS     = 3                         # pengulangan tiap pengujian (modul: minimal 3)

HNSW_M, EF_CONSTRUCT, EF_SEARCH = 16, 128, 128   # parameter HNSW disamakan
SEED        = 42                        # agar hasil dapat direproduksi