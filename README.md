# Benchmark Qdrant vs Chroma untuk Kebutuhan AI

**Kelompok 14** · 12S3102 Basis Data Lanjut · Institut Teknologi Del
Tugas W14S01 – Benchmark Basis Data NoSQL untuk Kebutuhan AI

| Nama | NIM | Penanggung Jawab |
|------|-----|------------------|
| Mia Nathania Sibuea | 12S24005 | **Qdrant** |
| Davina | 12S24047 | **Chroma** |

---

## 1. Gambaran Alur Pengerjaan

```mermaid
flowchart TD
    F0["FASE 0 · Setup repo<br/>(Mia)"] --> F1["FASE 1 · Kesepakatan bersama<br/>config + mesin + referensi awal"]
    F1 --> F2A["FASE 2A · Jalur Mia<br/>dataset, Qdrant, adapter"]
    F1 --> F2B["FASE 2B · Jalur Davina<br/>Chroma, adapter, harness"]
    F2A --> F3["FASE 3 · Integrasi<br/>tes data kecil, merge ke main"]
    F2B --> F3
    F3 --> F4["FASE 4 · Eksperimen penuh<br/>100.000 record x 3 ulang"]
    F4 --> F5["FASE 5 · Analisis hasil<br/>tabel + grafik"]
    F5 --> F6["FASE 6 · Laporan (ID)"]
    F6 --> F7["FASE 7 · Paper JICSA (EN)"]
    F7 --> F8["FASE 8 · Finalisasi & kumpul"]
```

**Prinsip:** kode dulu (repo) → laporan → paper. Hasil eksperimen di repo menjadi bahan laporan, lalu laporan menjadi bahan paper.

---

## 2. Alur Detail: Siapa Mengerjakan Apa dan Memasukkan Apa

### FASE 0 · Setup Repositori (Minggu 1)

| # | Langkah | Siapa | Yang dimasukkan ke repo |
|---|---------|-------|-------------------------|
| 0.1 | Buat repo GitHub `BDL_Kelompok14` (kosong, tanpa README otomatis) | Mia | – |
| 0.2 | Push kerangka kosong + README ini ke `main` | Mia | seluruh struktur folder, `.gitignore`, `README.md` |
| 0.3 | Undang Davina (Settings → Collaborators), lalu `git clone` | Mia → Davina | – |

### FASE 1 · Kesepakatan Bersama (Minggu 1)

| # | Langkah | Siapa | Yang dimasukkan ke repo |
|---|---------|-------|-------------------------|
| 1.1 | Putuskan **satu mesin** eksperimen dan isi tabel spesifikasi (bagian 3) | Berdua | `README.md` (spesifikasi mesin) |
| 1.2 | Tulis parameter bersama: N=100.000, dim 384, HNSW (M=16, ef_construct=128, ef_search=128), batch, jumlah query, top-k=10, ulang 3x, seed | Mia, Davina review | `src/config.py` |
| 1.3 | Sepakati **kontrak adapter** (bagian 4) | Berdua | – (sudah tertulis di README) |
| 1.4 | Buat grup Zotero bersama, mulai kumpulkan referensi (target 10 referensi awal) | Berdua | – (di Zotero) |
| 1.5 | Pastikan pilihan Qdrant + Chroma sudah terdaftar ke dosen | Berdua | – |

### FASE 2A · Jalur Mia – Data dan Qdrant (Minggu 1–2, branch `qdrant`)

| # | Langkah | Yang dimasukkan ke repo |
|---|---------|-------------------------|
| 2A.1 | `docker-compose.yml` layanan `qdrant` (versi di-pin, batas CPU/RAM sama dengan Chroma), jalankan dan cek dashboard | `docker-compose.yml` (bagian qdrant) |
| 2A.2 | `prepare_data.py`: 100.000 teks AG News + embedding MiniLM, hasil `data/dataset.npz` | `src/prepare_data.py` (dataset dibagikan lewat Drive, tidak di-commit) |
| 2A.3 | `qdrant_adapter.py` sesuai kontrak | `src/qdrant/qdrant_adapter.py` |
| 2A.4 | `requirements.txt` | `requirements.txt` |
| 2A.5 | Tulis profil Qdrant dimensi 1–7 (draf awal untuk laporan) dan referensi Qdrant | `docs/draft_profil_qdrant.md` |

### FASE 2B · Jalur Davina – Chroma dan Harness (Minggu 1–2, branch `chroma` dan `harness`)

| # | Langkah | Yang dimasukkan ke repo |
|---|---------|-------------------------|
| 2B.1 | `docker-compose.yml` layanan `chroma` (batas CPU/RAM sama dengan Qdrant) | `docker-compose.yml` (bagian chroma) |
| 2B.2 | `chroma_adapter.py` sesuai kontrak | `src/chroma/chroma_adapter.py` |
| 2B.3 | `benchmark.py`: harness memanggil adapter mana pun (uji dulu dengan data acak jika dataset belum ada) | `src/benchmark.py` |
| 2B.4 | `analyze.py`: baca `results/raw/*.json`, hasilkan mean ± SD dan grafik | `src/analyze.py` |
| 2B.5 | Tulis profil Chroma dimensi 1–7 (draf awal untuk laporan) dan referensi Chroma | `docs/draft_profil_chroma.md` |

### FASE 3 · Integrasi (Minggu 2)

| # | Langkah | Siapa | Yang dimasukkan ke repo |
|---|---------|-------|-------------------------|
| 3.1 | Tes kecil (`N_RECORDS=5000`, `REPEATS=1`) untuk kedua DB, perbaiki error | Mia (Qdrant), Davina (Chroma) | perbaikan kode |
| 3.2 | Buka Pull Request branch masing-masing ke `main`, saling review | Berdua | merge ke `main` |
| 3.3 | Isi bagian "Cara Menjalankan" di README | Mia | `README.md` |

### FASE 4 · Eksperimen Penuh (Minggu 2)

| # | Langkah | Siapa | Yang dimasukkan ke repo |
|---|---------|-------|-------------------------|
| 4.1 | Kembalikan config ke 100.000 record dan 3 kali ulang | Mia | `src/config.py` |
| 4.2 | Jalankan `benchmark.py qdrant` di mesin yang disepakati, catat disk dan memori | Mia | `results/raw/qdrant_raw.json` |
| 4.3 | Jalankan `benchmark.py chroma` di mesin yang sama, catat disk dan memori | Davina | `results/raw/chroma_raw.json` |
| 4.4 | Ambil screenshot (dashboard, terminal, output) | Mia (Qdrant), Davina (Chroma) | `docs/screenshots/qdrant_*.png`, `docs/screenshots/chroma_*.png` |
| 4.5 | Catat versi image/library final dan kendala yang muncul | Berdua | `README.md` (spesifikasi), `docs/kendala.md` |

### FASE 5 · Analisis Hasil (Minggu 3)

| # | Langkah | Siapa | Yang dimasukkan ke repo |
|---|---------|-------|-------------------------|
| 5.1 | Jalankan `analyze.py`, hasilkan tabel mean ± SD dan grafik | Davina | `results/summary.csv`, `results/charts/*.png` |
| 5.2 | Bandingkan hasil dengan benchmark di literatur, jelaskan jika berbeda | Berdua | `docs/analisis_hasil.md` |

### FASE 6 · Laporan Tugas, Bahasa Indonesia (Minggu 3)

| Blok | Isi | Penulis |
|------|-----|---------|
| A | Halaman judul, Pendahuluan, **Profil Qdrant** (dimensi 1–7), analisis AI: data latih, vector search/RAG, knowledge graph | Mia |
| B | **Profil Chroma** (dimensi 1–7), analisis AI: feature store, logging/memori agen, studi kasus RAG IT Del | Davina |
| C | Dokumentasi eksperimen: lingkungan, docker-compose, dataset, skrip, langkah, screenshot | Mia (Qdrant dan umum), Davina (Chroma) |
| D | Hasil mentah dan olahan, tabel, grafik, pembahasan | Davina |
| E | Tabel perbandingan 8 dimensi, Kesimpulan dan kendala | Berdua |
| F | Kontribusi anggota dan pernyataan AI generatif | Mia |
| F | Daftar pustaka dan lampiran tautan repo | Davina |

Output: `report/BDL_Kelompok14_Laporan.docx` dan `.pdf`.

### FASE 7 · Paper JICSA, Bahasa Inggris (Minggu 3)

Bagian depan bisa ditulis Mia sejak Fase 2 karena hanya berbasis literatur. Bagian belakang menunggu hasil Fase 5.

| Urutan | Bagian | Penulis | Perlu hasil eksperimen? |
|--------|--------|---------|-------------------------|
| 1 | Introduction | Mia | Tidak |
| 2 | Related Work | Mia | Tidak |
| 3 | Methods | Mia | Tidak |
| 4 | Results | Davina | Ya |
| 5 | Discussion (termasuk pemetaan kebutuhan AI) | Davina | Ya |
| 6 | Conclusion | Davina | Ya |
| 7 | Abstract dan Keywords | Mia (ditulis terakhir) | Ya |
| 8 | Acknowledgments (pernyataan AI) dan References | Davina | Tidak |

Output: `paper/BDL_Kelompok14_PaperJICSA.docx` dan `.pdf` (memakai template JICSA).

### FASE 8 · Finalisasi dan Pengumpulan

| # | Langkah | Siapa |
|---|---------|-------|
| 8.1 | Cek Turnitin: similarity dan deteksi AI maksimal 25% | Berdua |
| 8.2 | Cek referensi: lebih dari 20, minimal 80% jurnal 5 tahun terakhir, DOI tersedia | Davina |
| 8.3 | Cek README: skrip dapat dijalankan ulang sesuai petunjuk | Mia |
| 8.4 | Cek riwayat commit kedua anggota | Berdua |
| 8.5 | Kumpulkan di e-learning sesuai penamaan: `BDL_Kelompok14_Laporan.pdf/.docx`, `BDL_Kelompok14_PaperJICSA.docx/.pdf`, disertai tautan repo | Mia |

---

## 3. Spesifikasi Mesin Eksperimen

Kedua basis data dijalankan di **mesin yang sama** dengan batas Docker yang sama.

| Item | Nilai |
|------|-------|
| Mesin milik | _isi_ |
| CPU | _isi_ |
| RAM | _isi_ |
| OS | _isi_ |
| Versi Docker | _isi_ |
| Versi Qdrant | _isi_ |
| Versi Chroma | _isi_ |

## 4. Kontrak Antarmuka Adapter

Kedua adapter wajib memiliki kelas dengan metode berikut (nama dan parameter sama), agar harness dapat memanggil keduanya dengan cara yang sama:

```
reset()
insert(ids, emb, labels, texts)
wait_ready()
read(id)
filter_q(vec, label)
update(id, label)
search(vec) -> list id
```

## 5. Struktur Repositori

```
BDL_Kelompok14/
├── README.md
├── docker-compose.yml
├── requirements.txt
├── src/
│   ├── config.py                  (Mia)
│   ├── prepare_data.py            (Mia)
│   ├── benchmark.py               (Davina)
│   ├── analyze.py                 (Davina)
│   ├── qdrant/qdrant_adapter.py   (Mia)
│   └── chroma/chroma_adapter.py   (Davina)
├── data/                          (tidak di-commit)
├── results/
│   ├── raw/                       (hasil mentah)
│   └── charts/                    (grafik)
├── docs/
│   └── screenshots/
├── report/                        (laporan)
└── paper/                         (paper JICSA)
```

## 6. Cara Menjalankan

_Diisi pada Fase 3 setelah skrip teruji._

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d
python src/prepare_data.py
python src/benchmark.py qdrant
python src/benchmark.py chroma
python src/analyze.py
```

## 7. Aturan Kerja Bersama

- Mia bekerja di branch `qdrant`, Davina di branch `chroma` dan `harness`. Perubahan masuk `main` lewat Pull Request dan di-review anggota lain.
- Selalu `git pull` sebelum mulai bekerja. Commit sering dengan akun masing-masing, karena riwayat commit dipakai untuk penyesuaian nilai individu.
- Parameter eksperimen (dataset, HNSW, batch, jumlah ulang, batas Docker) harus sama untuk kedua basis data.
- Hasil eksperimen dan referensi harus asli dan dapat diverifikasi.
- Bagian yang terasa terlalu berat boleh ditukar antar anggota, selama kontribusi dicatat jujur di laporan.

## 8. Pernyataan Penggunaan AI Generatif

_Diisi saat finalisasi: alat AI yang dipakai, untuk bagian apa, dan bagaimana hasilnya diperiksa._
