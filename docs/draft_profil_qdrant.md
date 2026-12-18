# Profil Qdrant (Dimensi 1-7)

## 1. Tujuan dan latar belakang
(pengembang, tahun rilis, masalah yang diselesaikan)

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
n.d.-a).

## 3. Struktur penyimpanan dan arsitektur
(HNSW, segment, shard, replikasi)

## 4. Bahasa query dan API
(REST/gRPC, klien Python, filtering)

## 5. Konsistensi dan transaksi
(posisi CAP, model konsistensi, ACID)

## 6. Skalabilitas dan ketersediaan
(horizontal/vertikal, toleransi kegagalan, pemulihan)

## 7. Ekosistem dan operasional
(lisensi, cloud, integrasi AI, biaya)

## Referensi yang dipakai
- Qdrant. (n.d.-a). What is Qdrant? https://qdrant.tech/documentation/overview/what-is-qdrant/
- Qdrant. (n.d.-b). Qdrant overview. https://qdrant.tech/documentation/overview/