# FiberGrowth — FTTH Expansion Intelligence

Aplikasi screening area survei ekspansi FTTH, berdasarkan PRD di [docs/PRD.md](docs/PRD.md).

**Status: baseline MVP / prototipe lokal**, bukan release produksi. Demo kecamatan UAS dipertahankan, tetapi mode H3 baru memakai data yang diproses pengguna. Angka demo tidak boleh digunakan untuk keputusan ISP.

## Start

Python 3.11/3.12 recommended.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

- Demo: 18 kecamatan, langsung tampil.
- [Pilot Boyolali](docs/PILOT.md) tersedia bila snapshot audit lokal sudah dibuat. Matikan demo dan pilih pilot.
- H3: peroleh dataset nyata, ikuti [panduan ingest dan audit](docs/DATA.md), nonaktifkan demo dan upload CSV hasil pipeline.
- Greenfield: ranking pasar tanpa aset.
- Existing-network: upload GeoJSON WGS84 berisi garis fiber dan/atau titik POP yang eligible, atur radius serta bobot.
- Filter peta tidak mengubah clustering snapshot atau ranking global.
- Export CSV/Excel dan GeoJSON (mode H3).

Alternatif untuk demo lokal: `docker compose up --build` (akses http://localhost:8501). Container ini bukan deployment production dan belum menyediakan database atau autentikasi.

## Cek algoritma

```sh
python -m unittest discover -s tests -v
```

Test GIS dilewati bila dependensinya belum terpasang.

Clustering menggunakan log1p, StandardScaler, K-Means, kandidat k=2..6 dan pemilihan baseline berdasarkan Silhouette/DBI. Ranking pasar terpisah dari cluster. Data hilang tidak diisi median. Peta dan ranking didasarkan pada snapshot, jarak jaringan adalah garis lurus.

## Tahapan

- [x] Baseline demo, guard dataset kecil, evaluasi, ranking numerik, filter stabil.
- [x] Implementasi awal pipeline H3 (raster count + road layer), scoring greenfield/existing, ekspor GeoJSON.
- [ ] Audit sumber, download dan validasi dataset nyata Boyolali; jalankan integrasi end-to-end.
- [ ] UAT dengan aset ISP nyata dan validasi lapangan.
- [ ] PostGIS, FastAPI/React, autentikasi, background worker dan deployment produksi sesuai PRD.

Streamlit dipilih sementara untuk mempercepat validasi bisnis dan UAS. Notebook awal terdapat di docs/legacy_prepare_data_colab.ipynb hanya untuk referensi akademik; tidak terhubung ke aplikasi. Simulasi pelanggan lama tidak dipertahankan karena KK bukan homepass.
