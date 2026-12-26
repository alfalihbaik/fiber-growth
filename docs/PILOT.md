# Audit Boyolali · 26 Desember 2026

**Demo lokal dengan data aktual. Belum disetujui untuk keputusan ISP.**
Buka http://localhost:8501, matikan Mode demo UAS, pilih Pilot Boyolali · audit lokal.
Jika belum ada snapshot, ikuti langkah di bawah. Saat mencobanya di Safari, filter terakhir hanya menampilkan 803 sel yang diranking. Tambahkan kembali kategori data tidak cukup untuk melihat seluruh wilayah.

## Sumber dan keputusan

- [WorldPop 2025 R2025A alpha v1](https://hub.worldpop.org/geodata/summary?id=73823), Bondarenko dkk., University of Southampton, DOI 10.5258/SOTON/WP00839. Orang per piksel, 3 detik busur, WGS84, nodata -99999. CC BY 4.0 menurut portal dengan pengecualian sumber turunan. Verifikasi ketentuan rilis sebelum distribusi.
- [WorldPop Google BCB](https://hub.worldpop.org/geodata/summary?id=67668), Woods dkk., DOI 10.5258/SOTON/WP00772. Pada potongan Boyolali seluruh 347.420 piksel valid bernilai nol. Sumber ditolak. Penyebab belum terkonfirmasi. Jangan menafsirkan nol sebagai ketiadaan bangunan.
- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0, ekstrak Indonesia lokal Geofabrik 2026-12-01 20:58:13 UTC, sequence 4987. SHA256 66ce4b374849943ba57cc080dd4c57e695b4e68260e2bcb49cfa279d8a3a9b4c. Relasi 9687052 v21, 1.096,47 km² UTM 49S. Batas sementara perlu dibandingkan dengan batas resmi. Metadata geoBoundaries IDN-ADM2-22746128 merujuk 2020. Jalan terpilih 28.239 fitur yang beririsan, filter kelas di scripts/osm.sh, akses private/no dikeluarkan. Belum menjamin izin pemasangan.
- Footprint OSM memakai satu titik per geometri setelah deduplikasi ID dan geometri identik. 30 duplikat dibuang dalam bbox, 162.467 titik dalam AOI. Cakupan tidak diketahui, termasuk bangunan nonhunian. Tanpa titik dianggap tidak teramati. Angka ini tidak mengukur homepass.
- [BPS Boyolali, tabel 2025 menurut kelompok umur dan jenis kelamin](https://boyolalikab.bps.go.id/id/statistics-table/2/MTcwIzI%3D/jumlah-penduduk-menurut-kelompok-umur-dan-jenis-kelamin--jiwa-.html), diperbarui 19 September 2025. Jumlah kolom gabungan 14 kelompok umur 0–4 hingga 65+ sebesar 1.109.332 jiwa. WorldPop H3 1.129.201,32 (+1,79%). Perbedaan model, tanggal referensi dan batas dapat berkontribusi. Penyebab belum diisolasi dan angka tidak dikalibrasi ulang.

## Hasil QA

1.787 ID unik. 803 masuk model (44,9%), 984 dikeluarkan. Ada 838 sel dengan coverage populasi di bawah 80% termasuk 127 tanpa piksel valid, 472 tanpa titik bangunan, 126 dengan irisan wilayah di bawah 20%. Kategori tumpang tindih. 234 sel tanpa jalan terpilih perlu dicek. Untuk OSM, coverage_ratio hanya mengukur raster populasi. Kepadatan penduduk dibagi luas valid, bangunan dibagi luas irisan. Wilayah kurang terpetakan dapat terwakili terlalu sedikit.

Jumlah raster dengan pusat piksel di dalam AOI 1.129.089,92. Selisih agregasi H3 fraksional +0,0099% (target ≤1%). Hitungan titik teralokasi tepat sekali. Rerun menghasilkan SHA256 CSV fe9eb28751ad88a02c4c7342ee84e4afa84f09a62b3c7dd7226fe9e269af6459. Ingest dari input siap pakai 4,51 detik, puncak RSS sekitar 234 MiB pada pengulangan di Mac. Belum termasuk ekstraksi PBF dan belum menjadi benchmark server.

Tinjauan visual data/processed/review.png mencakup sepuluh sel terpadat, sepuluh terjarang berdasarkan kepadatan penduduk valid, dan sepuluh sel tepi. Merah batas AOI, hitam H3, biru titik bangunan, garis abu jalan, merah muda populasi tinggi, abu latar tanpa nilai raster. Beberapa sel padat memiliki titik terkonsentrasi pada sebagian sel. Sel tepi bisa mencakup sedikit sekali area dan peta aplikasi masih menampilkan heksagon penuh. Pemeriksaan ini sebatas konsistensi antarlayer.

## K-Means

log1p lalu StandardScaler, seed 42, n_init 20, tol 1e-8, scikit-learn 1.6.1.

| k | Silhouette | DBI | Inertia |
|---|---:|---:|---:|
| 2 | 0,3455 | 1,0820 | 1433,27 |
| 3 | 0,3402 | 1,0288 | 1068,03 |
| 4 | 0,3146 | 0,9716 | 827,01 |
| 5 | 0,2953 | 1,0181 | 712,61 |
| 6 | 0,2689 | 1,0638 | 628,05 |

Baseline memilih k=2 berdasarkan Silhouette tertinggi. Selisih terhadap k=3 kecil dan DBI terbaik di k=4. Cluster 0 (448 sel) memiliki median 1.051 jiwa, 99 bangunan dan 6,30 km jalan per km². Cluster 1 (355 sel) memiliki median 2.132 jiwa, 260 bangunan dan 10,72 km jalan per km². ARI 1 untuk lima seed. Tanpa populasi ARI 0,47–0,48 dan tanpa bangunan 0,71. Hasil sensitif terhadap fitur. Korelasi kepadatan populasi dengan jalan 0,81.

NumPy 2.0.2 di Python 3.9 lokal mengeluarkan RuntimeWarning matmul saat inisialisasi. Setelah toleransi konvergensi diperketat, perhitungan ulang jarak Euclidean SciPy mengonfirmasi centroid terdekat dan ketiga metrik untuk semua k dengan rtol 1e-9. Ulangi di Python 3.12 sebelum rilis.

## Uji aplikasi

14 tes lulus tanpa skip. Safari menampilkan ketiga tab, tile OSM dan H3. Setelah filter, CSV, Excel dan GeoJSON unduhan berisi 803 ID dalam urutan sama, skor cocok dan semua polygon valid saat dibuka dengan GeoPandas. QGIS belum diuji. AppTest memakai unggahan simulasi. Dua POP uji fiktif pada snapshot aktual dengan radius 3 km memberi 33 dan 16 sel eligible. Perubahan bobot pasar 70% ke 90% mengubah urutan POP B. Belum ada validasi dengan jaringan ISP nyata.

## Reproduksi dari direktori data bersih

Gunakan virtualenv README dan osmium CLI. Simpan kedua GeoTIFF asli di data/raw/ dengan nama asli dari tautan berikut. Dataset besar dan hasil tetap diabaikan Git.

- [Populasi](https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/IDN/v1/100m/constrained/idn_pop_2025_CN_100m_R2025A_v1.tif) SHA256 b428a90c3cd2b74b515becd6ad089a0212398636165ed3837a637c6f7e6a9a30
- [BCB untuk audit](https://data.worldpop.org/GIS/Covariates/Global_2015_2030/IDN/buildings/gl/BCB/v1_1/idn_buildings_count_BCB_gl_100m_v1_1.tif) SHA256 039a2201a06d19989a9d001106696acbd27841bfd0789176f4035073201386df

```sh
sh scripts/osm.sh "$HOME/Downloads/indonesia-261201.osm.pbf"
python scripts/prepare.py
python scripts/footprints.py
python -m fibergrowth.ingest --audit --aoi data/raw/boyolali.geojson \
  --population data/raw/population.tif --buildings data/raw/building_points.geojson \
  --roads data/raw/roads.gpkg --manifest data/raw/manifest.osm.json \
  --output data/processed/boyolali.audit.csv
python -m fibergrowth.evaluate
python -m scripts.check_metrics
python scripts/review.py
python -m unittest discover -s tests -v
```

Laporan .qa.json dan .model.json ada di samping CSV. Manifest audit menyimpan approved=false dan checksum. Jangan mengaktifkan snapshot untuk operasional. Prioritas lanjut ialah pembanding bangunan independen, validasi batas dan jalan, UAT minimal 10 wilayah dengan planner dan aset berizin. Perluasan Solo Raya menunggu pilot. PostGIS, autentikasi, isolasi proyek, uji restore, sinkronisasi peta–tabel dan deployment belum lulus gate. Compose config valid, akses Docker daemon ditolak.
