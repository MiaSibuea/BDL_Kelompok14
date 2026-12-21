# Profil Chroma (Dimensi 1-7)

> Draf awal dari dokumentasi resmi Chroma (diakses 20 Desember 2026).
> Bagian bertanda **[PERLU DICARI]** belum ada sumbernya; jangan diisi dari ingatan.
> Untuk paper, sumber dokumentasi ini harus dilengkapi artikel jurnal (target >= 80% jurnal, 5 tahun terakhir).

## 1. Tujuan dan latar belakang

Chroma adalah infrastruktur data sumber terbuka untuk AI yang dipakai pada
proses retrieval. Chroma memungkinkan penyimpanan embedding beserta metadata,
pencarian dengan vektor dense maupun sparse, serta penyaringan berdasarkan
metadata (Chroma, n.d.-a). Chroma berlisensi Apache 2.0 dan kode sumbernya
tersedia di GitHub (Chroma, n.d.-e). Fitur yang dicantumkan dokumentasi
meliputi penyimpanan dokumen dan metadata, pencarian vektor (dense, sparse,
dan hybrid), pencarian full-text dan regex, penyaringan metadata, serta
retrieval multimodal (Chroma, n.d.-a).

Dalam survei sistem manajemen basis data vektor, Chroma dikategorikan sebagai
sistem *native* yang sebagian besar berorientasi vektor, dengan tahun 2022
(Pan et al., 2024, Tabel 6). Chroma juga dipakai sebagai penyimpan vektor pada
aplikasi RAG di bidang biomedis dan klinis (Gomez-Cabello et al., 2025;
Toro et al., 2024).

**[PERLU DICARI]** Pengembang (perusahaan/pendiri) dan masalah yang
melatarbelakangi pembuatannya. Informasi di Wikipedia belum boleh dipakai
sebagai rujukan; cari dari sumber primer (rilis resmi di GitHub atau situs
perusahaan) atau artikel ilmiah.

## 2. Model data

Struktur data Chroma berjenjang: *tenant* (pengguna, tim, atau akun) berisi
*database*, dan database berisi *collection*. Nama collection harus unik dalam
satu database, dan tenant memberikan isolasi penuh (Chroma, n.d.-c). Setiap
item dalam collection memiliki ID unik, vektor embedding, metadata opsional,
dan dokumen. Collection diindeks secara independen untuk pencarian kemiripan
vektor, pencarian full-text, dan penyaringan metadata (Chroma, n.d.-c).

Metrik jarak yang didukung adalah `l2` (squared L2, bawaan), `ip` (inner
product), dan `cosine` (Chroma, n.d.-b). Metadata mendukung nilai skalar
(string, integer, float, bool) dan array dengan semua elemen bertipe sama;
array kosong dan array bersarang tidak didukung (Chroma, n.d.-d).

**Penerapan pada eksperimen kelompok.** Collection `bench` dibuat dengan
metrik cosine dan dimensi 384 mengikuti keluaran model all-MiniLM-L6-v2.
Karena nilai bawaan Chroma adalah `l2`, metrik cosine ditetapkan secara
eksplisit saat collection dibuat agar sama dengan Qdrant (Chroma, n.d.-b).
ID record bertipe string, sehingga ID bilangan bulat dari dataset diubah
menjadi string pada adapter.

## 3. Struktur penyimpanan dan arsitektur

Dokumentasi menyatakan arsitektur Chroma bersifat modular dan menyerahkan
sebanyak mungkin tugas penyimpanan ke subsistem yang teruji, seperti SQLite
dan penyimpanan objek cloud (Chroma, n.d.-c). Ada empat mode deployment:
*local* (library tertanam untuk prototyping), *single-node* (satu server untuk
beban kecil sampai menengah, umumnya di bawah 10 juta record), *distributed*
(multi-layanan untuk beban produksi besar), dan *Chroma Cloud* (layanan
terkelola dari Chroma distributed) (Chroma, n.d.-c).

Pada single-node, indeks vektor memakai HNSW dengan parameter `space`,
`ef_construction` (bawaan 100), `ef_search` (bawaan 100), dan `max_neighbors`
(bawaan 16). Parameter `ef_search`, `batch_size`, `sync_threshold`, dan
`resize_factor` dapat diubah setelah collection dibuat (Chroma, n.d.-b).
Chroma distributed dan Chroma Cloud memakai SPANN, bukan HNSW, dan parameter
SPANN tidak dapat dikustomisasi (Chroma, n.d.-b).

Pada versi distributed, komponennya adalah *gateway*, *log* (write-ahead log),
*query executor*, *compactor*, dan *system database*. Log dan indeks yang
sudah dibangun disimpan di cloud object storage, dengan SSD lokal sebagai
cache (Chroma, n.d.-f). Indeks HNSW pada single-node harus berada di RAM;
jika collection melebihi RAM, latensi meningkat tajam karena swapping
(Chroma, n.d.-h).

**Penerapan pada eksperimen kelompok.** Eksperimen memakai Chroma 1.5.9 mode
server tunggal (single-node) di Docker dengan `max_neighbors` = 16,
`ef_construction` = 128, dan `ef_search` = 128, sama dengan parameter HNSW
pada Qdrant. Berbeda dengan Qdrant yang menetapkan `hnsw_ef` pada setiap
query, Chroma menetapkan `ef_search` pada konfigurasi collection.

**[PERLU DICARI]** Rincian struktur segment Chroma single-node (halaman
arsitektur yang dibaca tidak menjelaskannya).

## 4. Bahasa query dan API

Klien Python terhubung ke server melalui `chromadb.HttpClient(host, port)`,
dan koneksi dapat diperiksa dengan `heartbeat()` (Chroma, n.d.-g).
Penyaringan metadata memakai parameter `where` dengan operator `$eq`
(implisit), `$gt`, `$gte`, `$lte`, `$in`, `$nin`, `$and`, `$or`, serta
`$contains` dan `$not_contains` untuk array (Chroma, n.d.-d).

**Penerapan pada eksperimen kelompok.** Filter pada eksperimen berbentuk
`where={"label": <angka>}` yang digabung dengan pencarian kemiripan.
Dokumentasi penyaringan metadata yang dibaca tidak menyebut adanya indeks
metadata (Chroma, n.d.-d), berbeda dengan Qdrant yang mendukung payload index
(lihat profil Qdrant). Pada eksperimen, query filter Chroma tercatat jauh
lebih lambat daripada operasi lain (rata-rata sekitar 1.150-1.650 ms pada 100.000
record). Dugaan keterkaitan dengan ketiadaan indeks metadata belum dibuktikan
dan perlu dinyatakan sebagai dugaan di Pembahasan.

## 5. Konsistensi dan transaksi

Pada Chroma distributed, penulisan dicatat ke write-ahead log dan baru
diakui ke klien setelah log menyimpannya secara persisten; log juga menjaga
atomisitas penulisan multi-record. Query executor berkoordinasi dengan log
agar hasil konsisten (Chroma, n.d.-f).

Survei Pan et al. (2024, Bagian 6.1) menggambarkan Chroma sebagai sistem
yang tersentralisasi (*centralized*). Survei yang sama menyatakan bahwa sistem
terdistribusi harus melepaskan konsistensi data yang kuat demi ketersediaan
tinggi, dan menyebut Qdrant tidak memberi jaminan konsistensi (Bagian 5.2);
untuk Chroma, bagian itu tidak memuat pernyataan serupa (Pan et al., 2024).
Patel et al. (2026, Bagian 4.1) menjelaskan Chroma yang dijalankan dalam mode
embedded: latensi rendah tanpa overhead jaringan, tetapi dengan hambatan
single-process dan tanpa penskalaan horizontal.

**[PERLU DICARI]** Posisi CAP dan dukungan transaksi/ACID untuk Chroma.
Survei Pan et al. (2024) tidak membahas CAP maupun ACID secara eksplisit,
dan dokumentasi resmi juga tidak menyatakannya. Tuliskan sebagai "tidak
dinyatakan dalam sumber yang ditinjau"; jangan menyimpulkan sendiri.

## 6. Skalabilitas dan ketersediaan

Single-node cocok untuk beban kecil sampai menengah (umumnya di bawah 10
juta record), sedangkan beban lebih besar diarahkan ke deployment
distributed (Chroma, n.d.-c). Pada versi distributed, komponen dapat
diskalakan terpisah, dan pemisahan compute dari storage memungkinkan
collection tumbuh tanpa bergantung pada satu mesin (Chroma, n.d.-f).
Pada single-node, jumlah embedding maksimum bergantung pada RAM; dokumentasi
memberi perkiraan N = R x 0,245 (N dalam juta embedding, R dalam GB RAM)
untuk embedding 1024 dimensi, dan tidak menyarankan RAM di bawah 2 GB
(Chroma, n.d.-h). Latensi naik seiring membesarnya collection, dan query
paralel efektif hingga sebanyak vCPU (Chroma, n.d.-h).

**[PERLU DICARI]** Replikasi dan pemulihan dari kegagalan pada single-node.

## 7. Ekosistem dan operasional

Chroma berlisensi Apache 2.0 (Chroma, n.d.-e). Chroma dapat dijalankan
secara lokal, di-host sendiri, atau memakai Chroma Cloud yang terkelola dan
serverless (Chroma, n.d.-a). Server dapat dijalankan dengan Docker
menggunakan volume `/data` untuk persistensi (Chroma, n.d.-g). Embedding
dapat dibuat dengan model apa pun, termasuk OpenAI, Cohere, Hugging Face,
dan sentence-transformers (Chroma, n.d.-a). Sejak versi 1.5.4 Chroma tidak
lagi mengumpulkan telemetri produk (Chroma, n.d.-e).

**[PERLU DICARI]** Biaya Chroma Cloud dan daftar integrasi framework AI
(mis. LangChain, LlamaIndex), dari halaman harga/integrasi resmi.

## Catatan temuan eksperimen yang relevan (untuk Pembahasan)

- Penyimpanan bind mount di Docker Desktop Windows memperlambat insert Chroma
  (sekitar 45 detik vs 1,75 detik untuk 5.000 record pada uji awal dengan
  named volume). Dicatat di docs/kendala.md.
- Insert 100.000 record memakan sekitar 1.960-2.000 detik (sekitar 50 rec/s)
  pada lingkungan ini.
- Recall@10 = 0,997 pada tiga pengulangan.

## Referensi jurnal (metadata sudah dicocokkan dengan halaman sumber)
- Gomez-Cabello, C. A., Prabha, S., Haider, S. A., Genovese, A., Collaco, B. G., Wood, N. G., Bagaria, S., & Forte, A. J. (2025). Comparative evaluation of advanced chunking for retrieval-augmented generation in large language models for clinical decision support. *Bioengineering, 12*(11), 1194. https://doi.org/10.3390/bioengineering12111194
- Muhetaer, M., Yusupu, A., Yifan, W., Mutalipu, M., & Hao, F. (2025). Medical QA dialogue datasets in RAG systems performance evaluation and ChatGPT optimization. *Scientific Reports, 15*, 44467. https://doi.org/10.1038/s41598-025-28015-4
- Pan, J. J., Wang, J., & Li, G. (2024). Survey of vector database management systems. *The VLDB Journal, 33*(5), 1591-1615. https://doi.org/10.1007/s00778-024-00864-x
- Patel, J., Dol, A., Chand, A., Soufargi, S., Sattari, S., Khwaja, M., & Rassool, R. (2026). Benchmarking open source vector databases. *Journal of Big Data and Artificial Intelligence, 4*(1). https://doi.org/10.54116/jbdai.v4i1.80
- Ramasubbareddy, S., Remya, S., Easwaramoorthy, S. V., Reddy, G. A. S., Cho, Y. Y., & Pillai, M. J. (2026). A unified benchmarking framework for vector databases in scalable embedding-based image retrieval systems. *Frontiers in Computer Science, 8*. https://doi.org/10.3389/fcomp.2026.1819991
- Toro, S., Anagnostopoulos, A. V., Bello, S. M., et al. (2024). Dynamic retrieval augmented generation of ontologies using artificial intelligence (DRAGON-AI). *Journal of Biomedical Semantics, 15*, 19. https://doi.org/10.1186/s13326-024-00320-3
  (Daftar penulis lengkap ada 30 orang; tulis sesuai aturan APA edisi yang dipakai.)

## Referensi dokumentasi resmi

- Chroma. (n.d.-a). *Introduction*. Chroma Docs. Diakses 20 Desember 2026, dari https://docs.trychroma.com/docs/overview/introduction
- Chroma. (n.d.-b). *Configure a collection*. Chroma Docs. Diakses 20 Desember 2026, dari https://docs.trychroma.com/docs/collections/configure
- Chroma. (n.d.-c). *Architecture*. Chroma Docs. Diakses 20 Desember 2026, dari https://docs.trychroma.com/docs/overview/architecture
- Chroma. (n.d.-d). *Metadata filtering*. Chroma Docs. Diakses 20 Desember 2026, dari https://docs.trychroma.com/docs/querying-collections/metadata-filtering
- Chroma. (n.d.-e). *Open source Chroma*. Chroma Docs. Diakses 20 Desember 2026, dari https://docs.trychroma.com/docs/overview/oss
- Chroma. (n.d.-f). *Distributed architecture*. Chroma Docs. Diakses 20 Desember 2026, dari https://docs.trychroma.com/reference/architecture/distributed
- Chroma. (n.d.-g). *Docker deployment*. Chroma Docs. Diakses 20 Desember 2026, dari https://docs.trychroma.com/guides/deploy/docker
- Chroma. (n.d.-h). *Performance*. Chroma Docs. Diakses 20 Desember 2026, dari https://docs.trychroma.com/guides/deploy/performance