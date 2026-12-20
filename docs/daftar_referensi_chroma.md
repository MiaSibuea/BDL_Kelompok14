# Daftar referensi (bagian Davina: Chroma, RAG, benchmark vector DB, NoSQL)

Status per 20 Des 2026. "Terverifikasi" = judul, penulis, jurnal, volume/nomor, tahun, dan DOI sudah dicocokkan dengan halaman sumbernya.
Tetap buka tautan DOI dan masukkan ke Zotero sendiri untuk memastikan.

## A. Artikel jurnal terverifikasi (8)

1. Patel, J., Dol, A., Chand, A., Soufargi, S., Sattari, S., Khwaja, M., & Rassool, R. (2026). Benchmarking open source vector databases. *Journal of Big Data and Artificial Intelligence, 4*(1). https://doi.org/10.54116/jbdai.v4i1.80
   - Chroma vs Qdrant dkk. Catatan: Chroma dijalankan embedded; cek apakah JBDAI terindeks.
2. Pan, J. J., Wang, J., & Li, G. (2024). Survey of vector database management systems. *The VLDB Journal, 33*(5), 1591-1615. https://doi.org/10.1007/s00778-024-00864-x
   - Dimensi 1, 3, 5, 6. Chroma: Tabel 6 (2022), Bagian 6.1 (centralized).
3. Ramasubbareddy, S., Remya, S., Easwaramoorthy, S. V., Reddy, G. A. S., Cho, Y. Y., & Pillai, M. J. (2026). A unified benchmarking framework for vector databases in scalable embedding-based image retrieval systems. *Frontiers in Computer Science, 8*. https://doi.org/10.3389/fcomp.2026.1819991
   - Pembanding metodologi (tanpa Chroma).
4. Gomez-Cabello, C. A., Prabha, S., Haider, S. A., Genovese, A., Collaco, B. G., Wood, N. G., Bagaria, S., & Forte, A. J. (2025). Comparative evaluation of advanced chunking for retrieval-augmented generation in large language models for clinical decision support. *Bioengineering, 12*(11), 1194. https://doi.org/10.3390/bioengineering12111194
   - Chroma + HNSW pada RAG klinis.
5. Muhetaer, M., Yusupu, A., Yifan, W., Mutalipu, M., & Hao, F. (2025). Medical QA dialogue datasets in RAG systems performance evaluation and ChatGPT optimization. *Scientific Reports, 15*, 44467. https://doi.org/10.1038/s41598-025-28015-4
   - Rujukan RAG umum (tidak menyebut Chroma).
6. Toro, S., Anagnostopoulos, A. V., Bello, S. M., et al. (2024). Dynamic retrieval augmented generation of ontologies using artificial intelligence (DRAGON-AI). *Journal of Biomedical Semantics, 15*, 19. https://doi.org/10.1186/s13326-024-00320-3
   - Memakai ChromaDB + HNSW. (30 penulis; ikuti aturan APA.)
7. Brown, A., Roman, M., & Devereux, B. (2025). A systematic literature review of retrieval-augmented generation: Techniques, metrics, and challenges. *Big Data and Cognitive Computing, 9*(12), 320. https://doi.org/10.3390/bdcc9120320
   - Tinjauan sistematis RAG (128 studi); Bagian 5.1.2 membahas vector database dan menyebut Chroma.
8. Khan, W., Kumar, T., Zhang, C., Raj, K., Roy, A. M., & Luo, B. (2023). SQL and NoSQL database software architecture performance analysis and assessments: A systematic literature review. *Big Data and Cognitive Computing, 7*(2), 97. https://doi.org/10.3390/bdcc7020097
   - Latar NoSQL: skalabilitas, konsistensi, sharding, insert/retrieval.

## B. Kandidat BELUM terverifikasi (cek sendiri di Google Scholar sebelum dipakai)

- Wang, M., Xu, X., Yue, Q., & Wang, Y. (2021). A comprehensive survey and experimental comparison of graph-based approximate nearest neighbor search. *Proceedings of the VLDB Endowment*. (Volume/halaman/DOI belum dicocokkan. Topik HNSW: bagian Mia.)
- "Performance Analysis of Chroma, Qdrant, and FAISS Databases" (2024). (Jurnal/penulis/DOI belum diketahui; halaman ResearchGate tidak bisa dibuka.)
- Malkov, Y. A., & Yashunin, D. A. HNSW, *IEEE TPAMI* (detail belum dicocokkan. Bagian Mia.)

## C. Preprint (arXiv), bukan jurnal; masuk kuota 20% non-jurnal

- Gao dkk., Retrieval-Augmented Generation for Large Language Models: A Survey (arXiv:2312.10997)
- Han dkk., A Comprehensive Survey on Vector Database: Storage and Retrieval Technique, Challenge (arXiv:2310.11703)
- Jing dkk., When Large Language Models Meet Vector Databases: A Survey (arXiv:2402.01763)

## Hitungan

- Terverifikasi jurnal: 8 dari target > 20 (semua 2023-2026).
- Kekurangan sekitar 12-14 lagi, termasuk bagian Mia (Qdrant, HNSW/ANN).