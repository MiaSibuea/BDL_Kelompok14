# Profil Qdrant (Dimensi 1-7)

## 1. Tujuan dan latar belakang

Qdrant adalah mesin pencari kemiripan vektor (*vector similarity search engine*) sumber terbuka yang ditulis dengan bahasa Rust dan berlisensi Apache 2.0 (Qdrant, n.d.-a). Qdrant dirancang untuk menyelesaikan masalah pencarian semantik berdimensi tinggi yang dipadukan dengan penyaringan metadata (*metadata filtering*) secara ekstensif.

Dalam survei sistem manajemen basis data vektor, Qdrant dikategorikan sebagai sistem *native* yang berfokus pada penyimpanan dan pencarian vektor menggunakan indeks khusus serta optimasi pemrosesan query (Pan et al., 2024). Qdrant juga banyak dibandingkan dengan basis data vektor sumber terbuka lain dalam konteks aplikasi *Retrieval-Augmented Generation* (RAG) dan temu kembali berbasis embedding (Patel et al., 2026; Ramasubbareddy et al., 2026).

## 2. Model data

Qdrant mengorganisasi data dalam bentuk *collection*, yaitu kumpulan data
bernama yang menjadi ruang pencarian. Semua vektor dalam satu collection
harus berdimensi sama dan dibandingkan dengan satu metrik jarak yang sama
(Qdrant, n.d.-a). Metrik yang didukung penuh adalah Euclidean, cosine
similarity, dan dot product (Qdrant, n.d.-a).

Unit data terkecil adalah *point*, yang terdiri dari vektor, ID opsional,
dan *payload*. Payload berupa objek JSON yang menyimpan metadata, misalnya
label atau teks asli (Qdrant, n.d.-a). ID point dapat berupa bilangan bulat
64-bit atau UUID (Qdrant, n.d.-b). Pada payload dapat dibuat *payload index*
agar filter metadata berjalan efisien dan digabungkan dengan pencarian
kemiripan (Qdrant, n.d.-b).

Satu point juga dapat memiliki lebih dari satu vektor, baik dense maupun
sparse. *Named vectors* dipakai untuk menyimpan beberapa jenis embedding
dalam satu point, sehingga pencarian semantik dan pencarian kata kunci
dapat digabungkan (Qdrant, n.d.-b).

**Penerapan pada eksperimen kelompok.**
Pada eksperimen ini, collection `bench` dibuat dengan dimensi 384
mengikuti keluaran model all-MiniLM-L6-v2, dengan metrik cosine karena
metrik ini umum dipakai untuk membandingkan kemiripan teks (Qdrant,
n.d.-a). Pada field `label` dalam payload juga dibuat *payload index*
untuk mendukung pengujian query terfilter.

## 3. Struktur penyimpanan dan arsitektur

Secara internal, satu collection di Qdrant dibagi menjadi beberapa *shard*, dan setiap *shard* menyimpan data dalam *segment* (Qdrant, n.d.-b). Setiap operasi penulisan dicatat terlebih dahulu ke *write-ahead log* (WAL) sebelum diproses lebih lanjut ke dalam segment.

Untuk pencarian kemiripan vektor (*Approximate Nearest Neighbor* / ANN), Qdrant menggunakan algoritma *Hierarchical Navigable Small World* (HNSW) (Malkov & Yashunin, 2020). Dalam mode terdistribusi, *shard* dapat direplikasi di beberapa node (*peer*) untuk meningkatkan ketersediaan dan distribusi beban kerja (Qdrant, n.d.-c).

**Penerapan pada eksperimen kelompok.** Eksperimen menggunakan image Docker `qdrant/qdrant:v1.12.5` yang dijalankan di Docker Desktop pada Windows (prosesor Intel Core i5-1335U). Batas container dikonfigurasi sebesar 4 CPU dan 5 GB pada `docker-compose.yml`, dengan total memori yang tersedia untuk Docker pada host (*Memory available to Docker*) sebesar `3,68 GiB` (`3,95 GB` / `3.951.845.376` bytes). Parameter HNSW ditetapkan sama dengan Chroma, yaitu `M = 16`, daftar kandidat konstruksi = 128, dan daftar kandidat pencarian (`hnsw_ef`) = 128. Berbeda dengan Chroma yang menetapkan `ef_search` pada konfigurasi collection, Qdrant menerima parameter `hnsw_ef` pada setiap query pencarian kemiripan. Vektor dan indeks disimpan di memori menggunakan *named volume* Docker.

## 4. Bahasa query dan API

Klien berkomunikasi dengan server Qdrant melalui antarmuka REST API atau gRPC, serta menggunakan pustaka klien resmi termasuk Python (`qdrant-client`) (Qdrant, n.d.-a, n.d.-b). Penyaringan metadata dilakukan menggunakan kondisi filter terhadap *payload* JSON yang dapat digabungkan dengan pencarian kemiripan vektor dan dipercepat menggunakan *payload index* (Qdrant, n.d.-d).

**Penerapan pada eksperimen kelompok.** Klien Python menggunakan `qdrant-client 1.12.1` untuk menjalankan operasi *bulk insert* (batch 1.000), pembacaan berdasarkan ID (*read by key*), query terfilter (`label`), pembaruan payload (*update*), dan pencarian kemiripan *top-10*. Pada eksperimen akhir (*named volume*, 100.000 record, tiga pengulangan), rata-rata latensi query terfilter Qdrant adalah 33,10 ± 2,64 ms (p95: 50,02 ± 4,18 ms; p99: 85,42 ± 14,35 ms).

## 5. Konsistensi dan transaksi

Dalam mode terdistribusi, Qdrant menggunakan protokol konsensus Raft untuk menjaga konsistensi topologi cluster dan struktur collection (Qdrant, n.d.-c). Namun, operasi level *point* (insert, update, delete) tidak melewati konsensus Raft, sehingga pembaruan atomik terdistribusi tidak dijamin.

Secara bawaan (*default*), Qdrant memprioritaskan ketersediaan (*availability*) dan *throughput*. Pengguna dapat memperketat perilaku ini melalui pengaturan *write consistency factor*, *read consistency*, dan *write ordering* (Qdrant, n.d.-c). Hal ini menempatkan perilaku bawaan Qdrant lebih dekat ke sisi *availability* dalam *trade-off* CAP—berdasarkan interpretasi arsitektural, bukan klasifikasi resmi vendor. Transaksi ACID penuh tidak boleh diasumsikan tersedia.

## 6. Skalabilitas dan ketersediaan

Qdrant mendukung penskalaan horizontal melalui mekanisme *sharding* dan replikasi antar-*peer* pada deployment terdistribusi (Qdrant, n.d.-c). Pendekatan ini memungkinkan pembagian beban penyimpanan dan query ke beberapa node sesuai pertumbuhan ukuran collection dan permintaan konkuren.

Pada mode satu node (*single-node*) seperti yang diuji pada eksperimen kelompok, seluruh data disimpan pada satu instance container dengan persistensi berbasis disk melalui *named volume*. Pengujian eksperimen kelompok tidak mencakup skenario multi-node, replikasi, maupun uji pemulihan kegagalan (*failover*).

## 7. Ekosistem dan operasional

Qdrant berlisensi Apache 2.0 dan tersedia sebagai perangkat lunak *self-hosted* (termasuk image Docker resmi) maupun layanan terkelola **Qdrant Cloud** yang menyediakan tingkatan gratis (*free tier*) (Qdrant, n.d.-a, n.d.-e). Kode sumbernya dikelola secara terbuka di GitHub.

Berdasarkan temuan perbandingan arsitektur dan eksperimen kelompok, Qdrant cocok dipertimbangkan sebagai kandidat layanan temu kembali (*retrieval service*) berorientasi produksi yang memerlukan penyaringan metadata dan jalur replikasi, dibandingkan dengan Chroma yang lebih cocok untuk tahap *prototyping* cepat.

## Catatan temuan eksperimen yang relevan (untuk Pembahasan)

- Pengujian awal Qdrant menggunakan *bind mount* di Docker Desktop Windows menghasilkan nilai *recall* mendekati nol dan waktu insert yang semakin lama. Setelah beralih ke *named volume*, *recall* kembali normal ke sekitar 0,998. Penyebab pasti anomali *bind mount* tersebut tidak diinvestigasi lebih lanjut, sehingga hasil awal diperlakukan sebagai bukti diagnostik dan dikeluarkan dari perbandingan utama.
- Hasil final (*named volume*, 100.000 record, rata-rata ± simpangan baku dari tiga pengulangan):
  - Insert time: `103,74 ± 13,10 s`
  - Insert throughput: `975 ± 126 records/s`
  - Read by key: mean `22,75 ± 0,31 ms`, p95 `35,63 ± 0,24 ms`, p99 `42,42 ± 1,27 ms`
  - Filtered query: mean `33,10 ± 2,64 ms`, p95 `50,02 ± 4,18 ms`, p99 `85,42 ± 14,35 ms`
  - Update: mean `24,87 ± 1,33 ms`, p95 `39,67 ± 0,94 ms`, p99 `46,04 ± 0,27 ms`
  - Similarity search: mean `31,44 ± 0,82 ms`, p95 `47,28 ± 2,07 ms`, p99 `67,61 ± 18,62 ms`
  - Search QPS (single client): `31,82 ± 0,82`
  - Recall@10: `0,9979 ± 0,0003`
- Qdrant dan Chroma dijalankan di dua laptop berbeda (Qdrant: Intel Core i5-1335U, `Memory available to Docker`: `3,68 GiB`; Chroma: Intel Core i7-13650HX). Oleh karena itu, selisih latensi dan throughput mencerminkan konfigurasi yang diuji dan tidak dapat diatribusikan sepenuhnya ke perbedaan *engine*.

## Referensi jurnal

- Malkov, Y. A., & Yashunin, D. A. (2020). Efficient and robust approximate nearest neighbor search using hierarchical navigable small world graphs. *IEEE Transactions on Pattern Analysis and Machine Intelligence, 42*(4), 824–836. https://doi.org/10.1109/TPAMI.2018.2889473
- Pan, J. J., Wang, J., & Li, G. (2024). Survey of vector database management systems. *The VLDB Journal, 33*(5), 1591–1615. https://doi.org/10.1007/s00778-024-00864-x
- Patel, J., Dol, A., Chand, A., Soufargi, S., Sattari, S., Khwaja, M., & Rassool, R. (2026). Benchmarking open source vector databases. *Journal of Big Data and Artificial Intelligence, 4*(1). https://doi.org/10.54116/jbdai.v4i1.80
- Ramasubbareddy, S., Remya, S., Veerappampalayam Easwaramoorthy, S., Sanjeeva Reddy, G. A., Cho, Y. Y., & Pillai, M. J. (2026). A unified benchmarking framework for vector databases in scalable embedding-based image retrieval systems. *Frontiers in Computer Science, 8*, 1819991. https://doi.org/10.3389/fcomp.2026.1819991

## Referensi dokumentasi resmi

- Qdrant. (n.d.-a). What is Qdrant? https://qdrant.tech/documentation/overview/what-is-qdrant/
- Qdrant. (n.d.-b). Qdrant overview. https://qdrant.tech/documentation/overview/
- Qdrant. (n.d.-c). Distributed deployment and consistency. https://qdrant.tech/documentation/guides/distributed_deployment/
- Qdrant. (n.d.-d). Payload indexing and filtering. https://qdrant.tech/documentation/concepts/indexing/
- Qdrant. (n.d.-e). Qdrant GitHub repository. https://github.com/qdrant/qdrant~