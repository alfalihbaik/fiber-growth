# FiberGrowth — Handover untuk Codex Lokal

**Tanggal:** 26 Desember 2026  
**Repository:** `alfalihbaik/fiber-growth`  
**Branch:** `main`  
**Baseline sebelum handover:** `56c55d0d1165f6969f4c27a61e5ef599b505b72b`  
**Status:** prototipe/baseline MVP, belum release production.

## 1. Konteks dan tujuan

FiberGrowth adalah project UAS Data Mining (kelompok clustering TI26R1, Universitas Duta Bangsa Surakarta) yang ingin dikembangkan menjadi aplikasi GIS praktis untuk membantu ISP menentukan area prioritas survei ekspansi FTTH. Target demo UAS: **4 Januari 2027**. Setelah kebutuhan akademik selesai, lanjutkan menuju MVP operasional ISP.

Judul: **FiberGrowth — Sistem Pendukung Keputusan Penentuan Wilayah Prioritas Ekspansi Jaringan FTTH Berbasis Geospatial Clustering (K-Means) Studi Kasus Solo Raya**.

Aplikasi tidak membutuhkan identitas pribadi pengguna internet. Objek analisis adalah wilayah, bukan orang. Gunakan data publik sebagai master data, dan aset jaringan dari ISP untuk menilai potensi pasar serta kedekatan infrastruktur. Hasil merupakan screening awal, bukan jaminan permintaan pelanggan, kelayakan engineering, atau BOQ final.

Cakupan awal: Boyolali sebagai pilot, lalu Solo Raya (Surakarta, Boyolali, Sukoharjo, Karanganyar, Klaten, Sragen, Wonogiri). Unit target H3 Resolution 8 (~0,737 km²/sel rata-rata); demo awal per kecamatan tetap tersedia untuk UAS. FiberGrowth nantinya dapat terintegrasi dengan GIS-Routing milik user, tetapi routing dan BOQ bukan target MVP saat ini.

## 2. Dokumen dan struktur repository

Baca terlebih dahulu:
- `docs/PRD.md` — PRD lengkap, tahap 0–8, sumber data, kontrak API target, acceptance gate dan Definition of Done.
- `docs/DATA.md` — prosedur pengambilan, lisensi, manifest, ingest, dan QA dataset.
- `README.md` — instalasi serta batasan baseline.

Kode yang tersedia:
- `app.py`: Streamlit dashboard, filter, peta Folium, mode Greenfield/Existing-network, evaluasi, ekspor.
- `fibergrowth/model.py`: K-Means, kualitas data, scoring dan ranking.
- `fibergrowth/geo.py`: pengukuran jarak aset, polygon H3 dan GeoJSON.
- `fibergrowth/ingest.py`: pipeline H3 dari raster populasi/bangunan, AOI dan jalan.
- `data/demo_kecamatan.csv`: data contoh 18 kecamatan dari tiga kabupaten/kota; **bukan data aktual yang tervalidasi**.
- `docs/legacy_prepare_data_colab.ipynb`: notebook awal UAS, BPS/Ookla per kecamatan, hanya referensi akademik.
- `tests/test_model.py`, `tests/test_geo.py`: unit/regression tests.
- `Dockerfile`, `compose.yaml`: demo lokal (tanpa PostGIS/auth); jangan dianggap production-ready.

## 3. Progress yang telah dikerjakan

Repository GitHub awalnya kosong. Baseline dibangun dari ZIP project UAS sebelumnya. Commit:
- `22a8298`: inisialisasi repository.
- `a10890d`: baseline MVP, H3 ingestion dan ISP scoring.
- `b2aa867`: Docker lokal dan GIS regression tests.
- `56c55d0`: ganti basemap CARTO menjadi OpenStreetMap.

Perbaikan dari prototipe awal:
1. Ranking menggunakan skor numerik, bukan urutan alfabetis label Tier.
2. Data inti kosong/tidak valid dikecualikan, bukan otomatis diisi median.
3. Guard minimal sampel dan cluster degeneratif.
4. Fit model pada snapshot lengkap; filter UI tidak mengubah model/ranking.
5. K-Means: log1p, StandardScaler, random_state=42, n_init=20, kandidat k=2..6, Silhouette/DBI/inertia dan profil cluster.
6. Pisahkan clustering karakteristik wilayah dari ranking pasar dan jaringan.
7. Tambahkan mode H3 dan Greenfield/Existing-network, upload aset GeoJSON, jarak lurus, ekspor CSV/XLSX/GeoJSON.
8. Pipeline awal raster population/building counts dan road density ke H3; manifest/checksum; laporan QA.
9. Ganti CARTO dengan **OpenStreetMap**, sesuai pilihan eksplisit user. Jangan menambahkan kembali CARTO/API key. Patuhi kebijakan tile server; untuk production skala besar pertimbangkan tile self-hosted, tidak melakukan bulk download public tiles.

**Validasi aktual yang telah dilakukan:** 6 unit test model lulus, 0 gagal; 3 test GIS skipped karena paket GIS tidak tersedia. Syntax compilation lulus. Perubahan basemap terverifikasi di GitHub, tetapi Streamlit di browser, Docker, GIS ingest, dan analisis data aktual belum diuji end-to-end. Jangan mengklaim sudah tervalidasi atau siap production.

## 4. Dataset dan audit

| Sumber | Referensi | Keterangan |
|---|---|---|
| WorldPop Population | https://hub.worldpop.org/geodata/summary?id=73823 | Indonesia 2025 R2025A (~100 m); estimasi, bukan sensus individual |
| WorldPop Building Count | https://hub.worldpop.org/geodata/summary?id=67668 | Raster buildings_count_BCB (~100 m); bukan homepass |
| OSM Java (Geofabrik) | https://download.geofabrik.de/asia/indonesia/java/ | Gunakan road line layer; alternatif bangunan bila raster tidak layak |
| geoBoundaries | https://www.geoboundaries.org/api/current/gbOpen/IDN/ADM2/ | Endpoint kandidat batas daerah; cek ketersediaan, versi, lisensi; pilih AOI Boyolali |
| BPS Boyolali | https://boyolalikab.bps.go.id/id/publication/2026/02/27/352c54409f949a19a95052ec/kabupaten-boyolali-dalam-angka-2026.html | QC populasi, tahun sebanding; indikator pelengkap |
| BPS Telekomunikasi | lihat PRD | Konteks agregat; jangan menganggap data kabupaten menjadi observasi H3 |
| Ookla Open Data | https://github.com/teamookla/ookla-open-data | Opsional riset; lisensi CC BY-NC-SA 4.0, jangan menjadi dependency bisnis tanpa izin |

Sumber telah diidentifikasi; **file aktual belum diunduh atau diverifikasi cakupan/isinya**. Audit sumber adalah prioritas. Simpan file raw lokal di `data/raw/` (gitignored), hasil di `data/processed/` (gitignored), jangan memasukkan raw dataset berukuran besar atau data ISP privat ke git. Manifest wajib memuat source_url, version, license, sha256, approved; approval hanya setelah review lisensi dan cakupan.

Pipeline mengagregasikan count raster menurut fraksi irisan piksel, mengukur road density, dan menyimpan flag kualitas. Gunakan EPSG:4326 untuk geometri dan UTM 49S untuk jarak/luas pilot. Validasi agregasi independen, data nodata, duplikasi, tepi AOI, serta visual minimal 30 sel. Jarak ke aset adalah garis lurus, bukan panjang pembangunan. Bangunan tidak otomatis rumah atau homepass.

## 5. Model dan formula ranking

Core H3: population_density, building_density, road_density. Transformasi log1p + StandardScaler. Jangan memasukkan akses internet agregat yang tidak bervariasi atau tidak valid ke fit. Pertahankan output cluster terpisah dari prioritas.

Market score (percentile terhadap snapshot):
- 35% population_est
- 35% building_count_est
- 20% population_density
- 10% road_density

Network score = 100 × max(0, 1 - distance_m / radius_m). Default radius 3.000 m. Default final score = 70% market score + 30% network score. Area di luar radius tidak diranking. Mode Greenfield = market score saja; tidak mengklaim kelayakan jaringan. Bobot belum dikalibrasi; lakukan analisis sensitivitas. Demo kecamatan menggunakan fitur demo terpisah.

## 6. Jalankan pada MacBook lokal

Gunakan project lokal yang sudah ada. Jika belum ada, clone; jika sudah ada cek status dan remote sebelum pull, jangan overwrite perubahan user.

```bash
git status
git remote -v
git pull --ff-only origin main

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
streamlit run app.py
```

Alternatif demo: `docker compose up --build`, buka http://localhost:8501. Jangan membuka akses publik tanpa auth dan kebijakan keamanan. Gunakan Python 3.11/3.12. MacBook user: Apple Silicon M4 Pro / RAM 24 GB; jangan memasang dependensi global tanpa perlu.

Contoh ingest (sesuaikan path aktual yang tervalidasi, jangan buat angka dummy):

```bash
python -m fibergrowth.ingest \
  --aoi data/raw/boyolali.geojson \
  --population data/raw/population.tif \
  --buildings data/raw/buildings.tif \
  --roads data/raw/roads.gpkg \
  --manifest data/raw/manifest.json \
  --output data/processed/boyolali.csv
```

Upload CSV H3 hasil pipeline, nonaktifkan mode demo, lakukan Greenfield. Upload GeoJSON WGS84 garis fiber/titik POP eligible untuk existing-network. KMZ/KML belum didukung langsung pada baseline; konversi GeoJSON atau implementasikan parser tervalidasi sesuai PRD.

## 7. Backlog prioritas dan gate kerja

### P0 — Kerjakan dahulu (data aktual dan demo UAS)
- [ ] Cek branch terbaru, local changes, dependensi/lisensi dan AGENTS.md bila ada.
- [ ] Jalankan sembilan test dengan seluruh dependensi GIS; perbaiki test/bug yang ditemukan dan buat bukti hasil.
- [ ] Jalankan Streamlit di browser, periksa semua tab, filter, export dan OpenStreetMap tanpa API key.
- [ ] Unduh sumber data aktual Boyolali dari referensi resmi; catat release/checksum/lisensi/coverage. Jika sumber tidak dapat diakses, laporkan URL dan kendala; jangan mengganti dengan data palsu.
- [ ] Buat AOI, ekstrak jalan, clip raster, jalankan ingest dan validasi QA; ukur waktu dan penggunaan memory.
- [ ] Latih model nyata, eksperimen k=2..6, catat Silhouette/DBI, profil cluster dan jumlah excluded.
- [ ] Uji Greenfield dan Existing-network dengan aset uji yang sah/berlabel; jika tanpa aset nyata, jangan klaim validasi feasibility ISP.
- [ ] Verifikasi ranking, export CSV/Excel/GeoJSON, peta dan alasan rekomendasi. Ambil screenshot aktual dan laporan QA untuk UAS.
- [ ] Setelah pilot lolos, perluas ke seluruh Solo Raya. Jaga data demo terpisah.

### P1 — MVP berikutnya
- [ ] Perbaiki edge geometry, provenance dan label kualitas per sel sesuai audit real.
- [ ] Dukungan upload KMZ/KML dengan validasi keamanan; pastikan aset eligible dan jarak dihitung dengan benar.
- [ ] Snapshot immutable, PostGIS, FastAPI, React/MapLibre, auth dan project isolation, worker queue, data registry, audit log, Docker deployment.
- [ ] UAT dengan planner ISP, validasi lapangan dan benchmark sesuai PRD.

### P2 — Di luar MVP awal
- Homepass terkalibrasi, ARPU/take rate, analisis CAPEX/OPEX.
- Integrasi GIS-Routing, routing aktual dan BOQ.
- Data coverage kompetitor yang berizin, CRM, supervised prediction setelah target aktual tersedia.

## 8. Instruksi untuk Codex yang melanjutkan

Mulai dengan membaca PRD dan memeriksa kondisi repo lokal, bukan rewrite seluruh aplikasi. Pertahankan Streamlit sebagai baseline sampai data dan model tervalidasi; UI React/FastAPI dilakukan bertahap. Fokus P0, buat task plan kecil, jalankan test setelah setiap perubahan, dokumentasikan data lineage dan gap yang masih ada. Jangan mempercantik UI terlebih dahulu atau mengubah metode utama tanpa alasan. Jangan commit data raw, kredensial atau aset privat ISP. Gunakan branch/commit yang jelas dan ikuti arahan user terkait push; periksa perubahan lokal sebelum melakukan git pull. Jika data nyata tidak bisa diunduh atau izin tidak jelas, laporkan blocker secara spesifik.

Keputusan akhir ISP membutuhkan survei dan validasi engineering; jangan menyebut angka estimasi pasar sebagai calon pelanggan aktual. Status MVP baru dapat dianggap selesai setelah gate tahap 0–5 PRD terpenuhi.
