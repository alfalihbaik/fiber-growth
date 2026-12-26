# PRD — FiberGrowth
## Sistem Pendukung Keputusan Ekspansi Jaringan FTTH Berbasis Geospatial Clustering

**Versi:** 1.0 • 18 Desember 2026  
**Status:** Draft siap implementasi bertahap; audit data wajib sebelum implementasi model  
**Target:** Aplikasi web GIS standalone untuk tim planning ISP  
**Judul akademik:** Rancang Bangun Sistem Pendukung Keputusan Ekspansi Jaringan FTTH Berbasis Geospatial Clustering Menggunakan Algoritma K-Means

---

## 1. Ringkasan produk

FiberGrowth membantu ISP memilih wilayah yang layak diprioritaskan untuk perluasan layanan FTTH. Sistem menggabungkan estimasi populasi, bangunan, akses jalan, indikator internet jika tersedia, dan aset jaringan milik ISP dalam grid geografis H3. K-Means mengelompokkan karakteristik pasar; mesin scoring terpisah menentukan prioritas ekspansi untuk masing-masing ISP.

Output utama MVP adalah peta interaktif, tabel wilayah prioritas, informasi dasar setiap area, alasan rekomendasi, kualitas data, serta ekspor hasil analisis. Sistem memberikan rekomendasi lokasi untuk survei lapangan, bukan jaminan permintaan pelanggan, kapasitas jaringan, izin pembangunan, ataupun desain teknik final.

### 1.1 Masalah bisnis
- Pemilihan lokasi ekspansi sering bergantung pada pengalaman tim dan survei tanpa pemetaan awal yang konsisten.
- Data demografi, bangunan dan jaringan fiber berada dalam format berbeda.
- ISP membutuhkan cara untuk membandingkan potensi pasar dengan kemudahan pembangunan jaringan.
- ISP kecil atau baru tidak selalu memiliki data pelanggan historis.

### 1.2 Tujuan dan non-tujuan
- Memungkinkan pengguna melakukan analisis awal tanpa data pribadi calon pelanggan.
- Menghasilkan prioritas area yang bisa dijelaskan dan direproduksi.
- Memisahkan potensi pasar dari kelayakan jaringan agar wilayah yang padat tetapi jauh dari aset tidak otomatis menjadi prioritas pembangunan.
- Menyiapkan fondasi integrasi dengan GIS-Routing.

**Bukan target MVP:** routing kabel otomatis, BOQ final, inventaris ODP/OLT lengkap, prediksi berlangganan berbasis AI, crawling kompetitor, integrasi billing/CRM, desain FTTH detail, biaya investasi presisi, dan otomatisasi ekspansi nasional.

## 2. Target pengguna dan cakupan

| Pengguna | Kebutuhan |
|---|---|
| Admin data | Mengimpor dan memvalidasi master dataset, melatih ulang model, memantau kualitas data |
| Network planner | Memilih wilayah, memuat aset, memperoleh ranking dan peta |
| Business/management | Menilai potensi wilayah, melihat alasan prioritas dan mengekspor hasil |

MVP berupa instalasi single-ISP dengan akun admin dan planner. Multi-tenant SaaS berada di luar scope MVP. Aset jaringan bersifat privat, tidak ditampilkan pada peta publik.

**Wilayah acuan:** Solo Raya (Surakarta, Boyolali, Sukoharjo, Karanganyar, Klaten, Sragen, Wonogiri).  
**Pilot pertama:** Boyolali; perluas ke seluruh Solo Raya setelah pipeline dan hasil pilot lolos QA.  
**Unit analisis:** H3 Resolution 8, luas rata-rata sekitar 0,737 km² per sel. Luas aktual dan luas irisan AOI dihitung per sel. Resolusi 9 dapat dipertimbangkan di versi lanjutan.

## 3. Tahapan pengembangan

| Tahap | Prioritas | Output / gate |
|---|---|---|
| 0 — Audit & data readiness | P0 wajib | Manifest sumber data; sampel Boyolali; izin penggunaan; QC coverage |
| 1 — Data foundation | P0 MVP | ETL reproducible; PostGIS; H3; tabel fitur spasial dan kualitas data |
| 2 — Clustering | P0 MVP | Model K-Means; evaluasi; profil setiap cluster; dataset hasil terverifikasi |
| 3 — ISP expansion scoring | P0 MVP | Upload aset; perhitungan jarak; ranking transparan; mode greenfield |
| 4 — Web GIS & export | P0 MVP | Dashboard siap digunakan; hasil analisis dan ekspor |
| 5 — UAT & deployment | P0 MVP | Docker Compose, dokumentasi, test, pilot dan rilis |
| 6 — Business feasibility | P1 setelah MVP | Homepass terkalibrasi, take rate, ARPU, CAPEX/OPEX skenario |
| 7 — Network planning | P2 | Integrasi GIS-Routing, routing aktual, ODP/OLT, BOQ, kapasitas |
| 8 — Intelligence | P3 | Coverage kompetitor berizin, integrasi CRM/sales, prediksi uptake terkalibrasi |

Estimasi awal satu pengembang berpengalaman: 5–7 minggu untuk tahap 0–5 jika data dapat diperoleh dan aset contoh tersedia. Ini bukan komitmen waktu; audit data menjadi penentu utama.

## 4. Tahap 0 — Audit sumber dataset

### 4.1 Data registry dan sumber konkret

| ID | Dataset / sumber | Cara mengambil | Format / granularitas | Pemakaian |
|---|---|---|---|---|
| DS-01 | [WorldPop Indonesia Population 2025 R2025A](https://hub.worldpop.org/geodata/summary?id=73823), DOI 10.5258/SOTON/WP00839 | Unduh GeoTIFF dari halaman dataset; arsipkan release dan checksum | Raster sekitar 100 m, estimasi jumlah orang/piksel | Wajib; jumlah dan kepadatan populasi |
| DS-02 | [WorldPop Building Count BCB Indonesia](https://hub.worldpop.org/geodata/summary?id=67668) | Pilih raster buildings_count_BCB dari halaman dataset | GeoTIFF sekitar 100 m, jumlah bangunan berdasarkan centroid | Kandidat utama bangunan; validasi tanggal survei, izin dan coverage |
| DS-03 | [Geofabrik Java OSM](https://download.geofabrik.de/asia/indonesia/java/) | Unduh java-latest.osm.pbf atau snapshot bertanggal; clip ke AOI dengan osmium; import | PBF; jalan, footprint bangunan, fasilitas | Wajib untuk akses jalan; alternatif jumlah bangunan jika DS-02 tidak layak; ODbL |
| DS-04 | [geoBoundaries gbOpen API](https://www.geoboundaries.org/api), endpoint kandidat https://www.geoboundaries.org/api/current/gbOpen/IDN/ADM2/ | Ambil metadata, cek cakupan Indonesia dan lisensi boundary, unduh URL GeoJSON dari respons; simpan release tetap | GeoJSON batas kabupaten/kota | Wajib untuk AOI; alternatif batas dari sumber pemerintah yang sah atau polygon yang diunggah |
| DS-05 | [BPS Statistik Telekomunikasi Indonesia 2025](https://www.bps.go.id/id/publication/2026/08/31/49c6f2edbe4fdc176175d833/statistik-telekomunikasi-indonesia-2025.html) | Unduh publikasi; identifikasi tabel dan level administrasi; ekstraksi CSV terverifikasi | PDF/tabel agregat Susenas/Podes | Konteks penetrasi internet; opsional dalam fitur model jika bervariasi pada level yang sah |
| DS-06 | [BPS Statistik Potensi Desa 2024](https://www.bps.go.id/assets/publication/2024/12/10/2f5217e2d6a695a0830290a7/statistik-potensi-desa-indonesia-2024.html) | Cari publikasi daerah/tabel kabupaten; ajukan data sesuai izin bila butuh level desa | PDF/tabel agregat; data desa individual belum dijamin | Opsional: konteks sinyal/infrastruktur telekomunikasi |
| DS-07 | [BPS Boyolali Dalam Angka 2026](https://boyolalikab.bps.go.id/id/publication/2026/02/27/352c54409f949a19a95052ec/kabupaten-boyolali-dalam-angka-2026.html) | Unduh tabel penduduk, rumah tangga jika tersedia, dan indikator relevan; catat tahun data, halaman, satuan serta kode wilayah | PDF/Excel/CSV jika tersedia; kabupaten/kecamatan | QA populasi, estimasi rasio orang per rumah tangga jika valid |
| DS-08 | [Ookla Open Data](https://github.com/teamookla/ookla-open-data) | Jika diizinkan, pilih fixed/mobile, tahun dan kuartal, unduh Parquet/SHP melalui pola S3 pada README; clip AOI | Tile sekitar 610 m; kecepatan, latency, tests, devices | Opsional riset nonkomersial; **dinonaktifkan pada mode bisnis tanpa lisensi yang sesuai** |
| DS-09 | ISP internal | Upload KMZ/KML/GeoJSON garis fiber dan/atau titik POP/OLT; CSV titik opsional | Geometri WGS84 latitude/longitude | Wajib hanya untuk mode existing-network |
| DS-10 | ISP internal / survei | Upload agregat pelanggan, homepass, coverage, lead dan take rate | CSV/GeoJSON agregat, tanpa PII | P1/P3; kalibrasi hasil, bukan syarat MVP |

**Catatan akses:** sumber dan halaman dokumentasi di atas telah diidentifikasi; file data mentah belum diunduh atau diverifikasi isinya dalam penyusunan PRD. Tahap 0 harus benar-benar mencoba unduhan dan memastikan cakupan Boyolali/Solo Raya. Batas administratif endpoint kandidat juga harus diuji. Sumber yang gagal tidak boleh diganti dengan data sintetis seolah-olah nyata.

### 4.2 Kebijakan kualitas dan penggunaan data
- WorldPop adalah estimasi model, bukan daftar individu atau sensus per bangunan. Simpan release dan disclaimer, termasuk status alpha R2025A jika digunakan.
- Bangunan termasuk nonhunian, bukan otomatis rumah tangga atau homepass. Pilih satu sumber count untuk setiap model version; jangan menjumlahkan raster bangunan dengan footprint OSM yang sama. Jika beralih sumber, dokumentasikan cakupan, latih ulang dan bandingkan.
- BPS: level administrasi mengikuti tabel yang tersedia; publikasi Podes nasional tidak otomatis menyediakan semua baris desa. Jangan menganggap data kecamatan sebagai observasi hexagon. Cek batasan reproduksi komersial/izin tertulis yang berlaku.
- Ookla: lisensi terbuka CC BY-NC-SA 4.0 dan perubahan cakupan wilayah tahun 2026. Perangkat penguji bukan jumlah pelanggan; tidak ada pengujian bukan berarti tidak ada internet. Jangan gunakan dalam build bisnis tanpa hak penggunaan; MVP tetap berjalan tanpa Ookla.
- OSM: atribusi © OpenStreetMap contributors; patuhi ODbL dan ketentuan penyedia tile. Infrastruktur ISP disimpan terpisah, tidak diunggah ke OSM.
- Cek lisensi spesifik setiap raster WorldPop dan geoBoundaries, termasuk ketentuan data turunan; jangan mendistribusikan data yang tidak boleh didistribusikan.
- Simpan data_source, source_url, source_release, reference_year, downloaded_at, spatial_resolution, CRS, unit, license, allowed_commercial, sha256, coverage, row_count, QA status; data yang belum approved tidak aktif.
- Bedakan actual_zero, missing, not_observed dan not_applicable. Data kosong tidak boleh berubah menjadi nol otomatis.
- Data demo harus diberi badge DEMO dan tidak boleh tercampur dengan data produksi.

### 4.3 Acceptance Gate
1. Dataset populasi, bangunan, jalan dan AOI berhasil dimuat atau tersedia pengganti berizin.
2. Minimal satu kecamatan Boyolali memiliki sampel grid, peta sumber, statistik coverage, dan validasi visual.
3. Periksa populasi agregat terhadap BPS menggunakan tahun sebanding; selisih dicatat dan dijelaskan, bukan dipaksa sama.
4. Manifest, checksum, lisensi dan laporan missing tersedia; sumber inti yang gagal memblokir rilis analisis nyata.
5. Data internet opsional yang tidak tersedia menghasilkan status 'data tidak tersedia', bukan angka palsu.

## 5. Tahap 1 — Data foundation dan penggabungan

### 5.1 Alur ETL
1. Simpan input asli di storage /raw/<dataset>/<version>; staging terpisah, read-only raw.
2. Pastikan tipe geometri, CRS, schema, kode wilayah dan tahun. Ubah geometri ke EPSG:4326 untuk penyimpanan; gunakan EPSG:32749 (UTM 49S) atau metode geodesik untuk pengukuran Solo Raya. Validasi rentang lat/lon, polygon dan garis.
3. Bentuk H3 res 8 untuk union AOI; gunakan metode penutup yang mencakup sel yang berpotongan boundary (bukan hanya centroid). Simpan full geometry, intersection geometry, area aktual dan area irisan. Gunakan h3_id string sebagai primary identifier.
4. Raster populasi/bangunan: ambil piksel yang beririsan; agregasikan value * fraksi luas irisan piksel (untuk count raster). Jangan menjumlahkan nilai density tanpa memperhitungkan luas. Pertahankan nodata dan catat fraksi coverage; pembobotan fraksi adalah estimasi.
5. Jika sumber bangunan OSM: deduplikasi footprint, pilih centroid/point-on-surface, tetapkan tepat satu H3 per bangunan; pisahkan tag hunian dan unknown. Hindari menghitung bagian bangunan sebagai bangunan tambahan; jika klasifikasi tidak diketahui, jangan menganggap hunian.
6. Potong jalan pada batas sel, hitung panjang jalan publik yang relevan sekali per segmen. Road density merupakan proksi aksesibilitas, bukan panjang kebutuhan kabel.
7. Buat tabel crosswalk H3–administrasi dengan kode wilayah resmi/crosswalk terverifikasi dan proporsi irisan. Proporsi populasi dapat digunakan bila tersedia. Angka persentase BPS lintas wilayah di-weight sesuai denominator atau diberi label proxy; jangan mendisagregasi total secara naif. Simpan level sumber; konteks kabupaten tidak menjadi pengukuran per desa.
8. Dataset internet opsional: overlay tile dan gunakan bobot tests yang disesuaikan dengan irisan hanya sebagai estimasi; jangan mengklaim unique devices yang dijumlahkan antar tile sebagai individu unik. Simpan jumlah data dan coverage.
9. Buat tabel fitur per H3 dengan version, asal kolom dan indikator missing. Gunakan normalized density berdasarkan luas valid; sel irisan sangat kecil (default <20% sel) ditandai edge dan dikecualikan dari fit; tetap bisa tampil dengan status.
10. Validasi hasil, publish snapshot secara atomik. Jika ETL gagal, versi aktif sebelumnya tetap dapat dipakai.

### 5.2 Data dictionary utama

| Field | Tipe / unit | Sumber | Fungsi |
|---|---|---|---|
| h3_id | string | H3 | Join key |
| geom, geom_aoi | Polygon | H3 + AOI | Peta dan spatial join |
| area_km2, coverage_ratio | decimal | GIS | Denominator dan kualitas |
| population_est | decimal orang | DS-01 | Potensi pasar |
| population_density | orang/km² | DS-01 | Feature clustering |
| building_count_est | decimal bangunan | DS-02 / DS-03 | Proksi pasar |
| building_density | bangunan/km² | DS-02 / DS-03 | Feature clustering |
| road_length_m | meter | DS-03 | Proksi akses |
| road_density | km/km² | DS-03 | Feature clustering |
| avg_household_size | orang/RT, nullable | DS-07 | Estimasi RT, jika tersedia |
| household_est | decimal RT, nullable | populasi/avg_household_size | Estimasi bukan homepass |
| internet_access_pct | %, nullable | BPS | Konteks, level sumber tercatat |
| speed_down_mbps, tests | nullable | data berizin | Konteks tambahan |
| data_quality, quality_reasons | enum/array | QA engine | Layak/rendah/tidak cukup |
| cluster_id, cluster_version | nullable | K-Means | Segmentasi |
| distance_fiber_m, distance_pop_m | meter, nullable | DS-09 | Skoring ISP |
| market_score, network_score, rank_score | 0–100, nullable | scoring | Prioritas |
| analysis_id, dataset_version | string | sistem | Reproduksi hasil |

Jarak dan skor ISP disimpan di hasil analisis terpisah, bukan di master H3 publik.

### 5.3 Tabel database
- data_sources, dataset_versions, etl_jobs, qa_reports
- admin_areas, h3_cells, h3_admin_crosswalk, h3_features
- model_runs, model_profiles, h3_clusters
- users, isp_projects, asset_uploads, fiber_segments, network_nodes
- analysis_runs, analysis_cell_results, exports, audit_logs

Index GiST pada geometri, B-tree pada h3_id/version/project, dan unique composite key untuk setiap snapshot. Job impor idempotent; status queued/running/succeeded/failed dan progress.

### 5.4 Acceptance Gate
- Semua geometri aktif valid dan setiap H3 ID unik per snapshot.
- Uji raster count konservatif: total agregasi sel pada AOI sebanding dengan total zonal AOI, toleransi numerik target <=1% (bukan dibanding sensus).
- QC minimal 30 sel yang mencakup area urban/rural/edge; periksa data sumber, jalan dan bangunan.
- Uji nol vs nodata, sel lintas wilayah, footprint duplikat, rerun identik, dan kegagalan impor.
- Hasil ETL dapat diulang menggunakan file manifest dan perintah CLI yang didokumentasikan.

## 6. Tahap 2 — Machine learning K-Means

### 6.1 Baseline MVP
**Objek:** sel H3, bukan individu pelanggan.  
**Core features:** log1p(population_density), log1p(building_density), log1p(road_density), kemudian StandardScaler.  
Indikator internet yang terlalu kasar atau konstan dalam AOI tidak dipakai untuk fit. Tambahkan hanya dalam eksperimen terpisah jika tersedia secara sah, variatif, dan cakupan memadai. Jarak aset ISP tidak dipakai untuk fit pasar.

### 6.2 Pipeline
- Keluarkan sel data inti tidak cukup, sel tanpa indikasi permukiman (populasi dan bangunan keduanya nol yang benar-benar terverifikasi), dan sel edge kecil dari fit; tampilkan status masing-masing.
- Cek korelasi; bila populasi dan bangunan sangat berkorelasi, laporkan sensitivitas model dengan menghilangkan salah satu untuk menghindari bobot ganda.
- Fit scaler dan K-Means pada snapshot data yang valid; kandidat k=2..6 (kurangi rentang jika jumlah sampel tidak cukup). random_state=42, n_init=20 sebagai baseline. Default eksplorasi k=4, tetapi pemilihan akhir berbasis hasil.
- Ukur silhouette, Davies-Bouldin, inertia/elbow, ukuran cluster, stabilitas antar seed dan interpretabilitas spasial. Jangan menetapkan ambang silhouette universal atau mengklaim akurasi klasifikasi.
- Tolak hasil cluster degeneratif; bila sangat kecil (default <2% sampel), evaluasi apakah outlier atau segmen nyata. Dokumentasikan keputusan.
- Mapping label berdasarkan profil centroid asli/median, misalnya kepadatan tinggi, permukiman sedang, permukiman tersebar, akses rendah. Cluster label tidak otomatis berarti prioritas bisnis.
- Simpan scaler, model trusted artifact, versi pustaka, features, random seed, snapshot, evaluasi, profil, timestamp, jumlah excluded. Jangan memuat artifact tidak tepercaya.
- Untuk evaluasi akademik: bandingkan stabilitas spasial menggunakan holdout berbasis blok wilayah atau kabupaten jika mengevaluasi generalisasi; label pelanggan tidak diperlukan untuk clustering. Jika ada data penjualan aktual, validasi hubungan skor dengan uptake sebagai evaluasi terpisah.

### 6.3 Acceptance Gate
- Model fit sungguhan pada dataset QA-approved; minimal dua cluster nonkosong; metrik dan konfigurasi tersimpan.
- Profil cluster dapat menjelaskan median fitur, jumlah sel dan distribusi.
- Rerun versi dan seed sama menghasilkan label dan skor konsisten (toleransi float numerik).
- Peta menunjukkan data tidak cukup secara visual berbeda dari cluster rendah. Tidak ada label 'tidak ada internet' disimpulkan dari data hilang.

## 7. Tahap 3 — Input ISP dan expansion scoring

### 7.1 Form user

| Input | Wajib | Default / format |
|---|---|---|
| Nama proyek | Ya | teks |
| Wilayah target | Ya | kabupaten/kota atau polygon custom dalam scope master data |
| Mode analisis | Ya | Greenfield / Existing-network |
| Garis fiber existing | Untuk mode existing: garis atau titik POP/OLT minimal salah satu | KMZ/KML/GeoJSON LineString/MultiLineString |
| POP/OLT | Untuk mode existing: alternatif atau pelengkap garis fiber | KMZ/KML/GeoJSON Point atau CSV asset_id,name,latitude,longitude,type |
| Radius pencarian | Existing saja | 3.000 m, dapat diubah |
| Bobot pasar vs jaringan | Existing saja | 70% pasar, 30% jaringan |
| Top N hasil | Tidak | 20, pengguna dapat menampilkan semua |

Bila tidak ada jaringan, mode greenfield tetap menghasilkan ranking **potensi pasar saja**, tanpa klaim biaya, konektivitas atau feasibility. File yang tidak valid harus ditolak dengan alasan; pengguna bisa melihat preview aset dan jumlah record diterima/ditolak. Tidak perlu nama pelanggan, NIK, nomor telepon atau password jaringan.

### 7.2 Analisis spasial
- Jarak dari titik representatif permukiman jika tersedia, jika tidak gunakan point-on-surface sel dengan label metode; ukur ke garis fiber atau titik POP/OLT terdekat (meter). Simpan id aset dan jenis referensi.
- Jarak garis lurus merupakan proksi, bukan rute pembangunan. Aset di luar AOI yang masih dalam radius juga diperhitungkan. Radius adalah filter feasibility, bukan jaminan akses jaringan.
- Jangan menganggap semua garis fiber adalah jaringan yang dapat digunakan. User memilih aset eligible; tanpa informasi kapasitas, beri status belum diverifikasi.
- ODP, coverage aktual, spare port, crossing, perizinan dan routing actual ditunda ke tahap 7.

### 7.3 Formula MVP (konfigurasi awal, kalibrasi setelah pilot)
Gunakan percentile ranking 0–100 dengan referensi snapshot pasar yang tetap, bukan dihitung ulang setiap user mengubah batas AOI. Gunakan peringkat rata-rata untuk nilai seri.
- market_score = 0,35 * percentile(population_est) + 0,35 * percentile(building_count_est) + 0,20 * percentile(population_density) + 0,10 * percentile(road_density).
- Hindari sel edge kecil dan data inti rendah dari prioritas; bila indikator kuat berkorelasi, uji sensitivitas dan dokumentasikan bobot.
- network_score = 100 * max(0, 1 - distance_to_eligible_asset_m / radius_m).
- rank_score = 0,70 * market_score + 0,30 * network_score.
- Existing-network: tampilkan sel di luar radius sebagai 'di luar jangkauan analisis', bukan prioritas teratas; jika tidak ada aset valid, skor jaringan null dan analisis existing gagal dengan petunjuk beralih greenfield.
- Greenfield: rank_score = market_score, network_score null. Tidak boleh disandingkan sebagai perbandingan skor identik dengan existing-network.
- Contoh: market=80, jarak=600m, radius=3.000m, network=80, rank=80.
- Tampilkan kategori relatif: top 20% prioritas survei, 20–50% menengah, sisanya rendah pada hasil eligible; pisahkan cluster label dan prioritas, jangan mengklaim probabilitas pelanggan.
- Tie-break: market_score desc, distance asc (jika ada), h3_id asc. Simpan bobot, radius, model version dan dataset version per analysis_run.

### 7.4 Acceptance Gate
- Dua jaringan ISP berbeda dapat mengubah ranking pada snapshot pasar yang sama.
- Uji jarak dengan geometri yang diketahui dan unit meter; uji radius tepat di batas.
- Uji greenfield, existing tanpa aset, upload rusak, dan proyek tidak berhak akses.
- Bobot valid 0..1 dan jumlahnya 1; perubahan bobot meregenerasi skor.
- Setiap hasil berisi alasan singkat berdasarkan faktor sebenarnya, mis. 'bangunan tinggi, aset terdekat 250 m; kapasitas belum diperiksa'.

## 8. Tahap 4 — Aplikasi web

### 8.1 Halaman dan kebutuhan fungsional

| Halaman | Fitur wajib |
|---|---|
| Login | Admin dan planner, session/token aman |
| Dashboard proyek | Daftar proyek, snapshot data, status dan hasil analisis |
| Data management (admin) | Registry sumber, ingest job, QA, model run, versi aktif |
| New analysis | Wilayah, draw polygon, mode, upload aset, radius, bobot, preview |
| Map results | Hexagon berwarna menurut cluster atau prioritas, layer aset, legend, zoom, filter, popup |
| Ranking | Sort/filter, rank, H3, kabupaten/kecamatan jika tersedia, estimasi populasi & bangunan, skor, jarak dan alasan |
| Detail cell | Profil cluster, data source/year/granularity, status QA, faktor ranking, catatan batasan |
| Export | CSV dan GeoJSON wajib; KML/KMZ bila mudah dan lolos QA; PDF laporan kelayakan tahap 6 |

UX: peta dan tabel tersinkron — memilih sel pada peta menyorot baris; memilih baris memusatkan peta. Cluster dan prioritas menggunakan legend terpisah. Null ditampilkan “— / tidak tersedia”. Pengguna dapat memilih layer dan melihat atribusi; jangan gunakan warna saja untuk menyatakan makna.

### 8.2 Contoh hasil akhir aplikasi (data ilustratif, bukan prediksi Boyolali)

Dashboard analisis: Mode existing-network; radius 3 km; snapshot v1; model k=4; area target terpilih.

| Rank | Sel (contoh) | Est. penduduk | Est. bangunan | Cluster | Jarak fiber | Skor pasar | Skor jaringan | Skor akhir |
|---:|---|---:|---:|---|---:|---:|---:|---:|
| 1 | H001 | 1.200 | 320 | Padat | 250 m | 90 | 91,67 | 90,50 |
| 2 | H002 | 850 | 210 | Sedang | 100 m | 80 | 96,67 | 85,00 |
| 3 | H003 | 950 | 240 | Padat | 900 m | 85 | 70,00 | 80,50 |
| — | H004 | 350 | 90 | Tersebar | 3.500 m | 42 | 0 | Di luar radius |
| — | H005 | — | — | Tidak cukup data | 150 m | — | 95 | Tidak diranking |

Klik H001: aplikasi menampilkan polygon di peta, populasi 1.200 (estimasi), 320 bangunan (tidak seluruhnya rumah), jarak garis lurus 250 m, sumber data dan tahun, profil cluster, rincian skor, serta status **prioritas survei — kelayakan engineering belum diperiksa**.

**Deliverable MVP:** aplikasi yang bisa dijalankan dari browser, database berisi snapshot master data nyata setelah lolos audit, hasil K-Means dan ranking, aset ISP terpisah, ekspor hasil area, README, Docker Compose, script ETL/model, QA report, dan contoh proyek demo berlabel.

### 8.3 Kontrak API minimum
- POST /api/auth/login; POST /api/auth/logout
- GET /api/data-snapshots; GET /api/models
- GET /api/admin-areas; GET /api/coverage
- POST /api/projects; GET /api/projects/{id}
- POST /api/projects/{id}/assets (multipart); GET /api/jobs/{id}
- POST /api/projects/{id}/analyses (AOI, mode, radius_m, weights, snapshot_id, model_id)
- GET /api/analyses/{id}/summary; GET /api/analyses/{id}/cells?bbox=&limit=&offset=
- GET /api/analyses/{id}/cells/{h3_id}; GET /api/analyses/{id}/export?format=csv|geojson
- Admin endpoints untuk import/fit/publish snapshot dengan kontrol akses.

Analysis dan upload menghasilkan job ID; status, persentase, pesan dan error terstruktur. Hindari menunggu long-running ETL melalui request HTTP. Untuk ekspor besar gunakan background job.

## 9. Tahap 5 — Arsitektur, pengujian dan rilis

### 9.1 Stack pilihan
- Backend FastAPI + Python, SQLAlchemy/GeoAlchemy2, Alembic.
- PostgreSQL + PostGIS, H3 Python library; Rasterio/GeoPandas/Shapely/pyproj, osmium/osm2pgsql untuk ETL; scikit-learn untuk clustering.
- Frontend React + TypeScript + MapLibre GL JS; peta tiles dari provider berizin atau self-hosted. Gunakan GeoJSON terfilter bbox untuk MVP, vector tiles jika diperlukan.
- Redis + worker queue (RQ atau Celery, pilih satu) untuk impor, training dan analysis.
- Docker Compose: web, backend, postgres, redis, worker, reverse proxy. Siapkan volume database dan raw file, .env.example tanpa secret, healthcheck, backup/restore.

Struktur repo:
    apps/web/
    apps/api/
    packages/geospatial/
    packages/ml/
    pipelines/ingest/
    pipelines/qa/
    migrations/
    tests/
    infra/
    docs/
    docker-compose.yml

### 9.2 Non-functional requirements
- Target pilot server 4 vCPU / 8 GB RAM; uji dengan dataset aktual. ETL regional tidak dilakukan setiap klik, dan resource ingest seluruh Jawa harus diukur terpisah.
- Target setelah data siap: peta initial visible area <3 detik p95, query tabel <2 detik p95, scoring AOI <=10.000 sel dengan <=10.000 segmen/titik dalam <60 detik p95 pada server uji; benchmark dan optimalkan bila gagal. Tidak menjanjikan performa sebelum pengujian.
- Upload maks awal 100 MB, batas decompression 500 MB dan jumlah fitur configurable. Validasi ZIP/KMZ terhadap path traversal, zip bomb, XML external entity; parse tanpa akses network; hindari remote KML link.
- RBAC server-side, project ownership, TLS, password hash aman, proteksi brute-force, validasi schema, query parameterized, sanitized log, tidak ada secret/PII dalam log.
- Backup database dan manifest; lakukan test restore. Job dapat dicoba ulang secara aman, publish snapshot atomik. Simpan audit pengguna dan versi hasil.
- Bahasa UI Indonesia; label teknis FTTH tetap konsisten; desktop-first, usable pada tablet.

### 9.3 Checklist UAT dan release
- [ ] Sumber inti berhasil diambil dan lisensi disetujui untuk deployment yang dimaksud.
- [ ] Data pilot nyata dan laporan QA tidak memiliki error pemblokir.
- [ ] Model K-Means terlatih, metrik, profil dan model card tersedia.
- [ ] Analisis greenfield berhasil hanya dengan memilih wilayah.
- [ ] Analisis existing berhasil dengan jaringan contoh yang sah; ranking berubah ketika aset/bobot berubah.
- [ ] Peta dan ranking tersinkron; tooltip provenance, missing dan batasan tampil.
- [ ] Ekspor CSV/GeoJSON sesuai filter/snapshot dan dapat dibuka di QGIS.
- [ ] Unit test ETL, spatial, scoring; integration test API/job; E2E upload sampai export.
- [ ] Benchmark dicatat dan batas yang tidak tercapai diperbaiki atau disepakati.
- [ ] Security test upload, auth, isolasi proyek, dan prosedur backup/restore lolos.
- [ ] Planner melakukan review minimal 10 area beragam ranking; catat alasan setuju/tidak setuju dan tindak lanjut. Jangan menyebut hasil 'akurat' tanpa validasi eksternal.
- [ ] README mencakup install, konfigurasi, import, re-train, release, rollback.
- [ ] Demo synthetic dipisahkan dan berlabel.

## 10. Tahap 6 — Business feasibility (setelah MVP)

- Input ARPU, take rate, budget, tarif kabel, biaya perangkat, biaya per instalasi, biaya operasi, target rollout, homepass tervalidasi.
- Hitung estimasi subscriber = homepass eligible × take rate. Bangunan mentah tidak boleh disebut homepass; definisi dan konversi harus berdasarkan validasi tipe hunian dan coverage.
- Simulasi konservatif/baseline/optimistis dengan parameter yang dapat diubah. Revenue bulanan = subscriber aktif × ARPU; arus kas bersih memperhitungkan CAPEX awal, OPEX, biaya instalasi, rollout bertahap, churn jika tersedia.
- Payback period ditentukan dari arus kas kumulatif, bukan hanya asumsi semua pelanggan aktif pada bulan pertama.
- Hasil: ranking disertai range kebutuhan investasi, sensitivitas take rate dan laporan kelayakan; data input manajemen harus terlihat, bukan rekomendasi keuangan pasti.
- Gate: angka contoh hitung manual dan hasil sistem cocok; validasi minimal terhadap data aktual proyek ISP.

## 11. Tahap 7 — Network planning & integrasi GIS-Routing

- Tambahkan POP/OLT/ODP, spare port, coverage existing, kondisi fiber, jalur jalan, closure dan kapasitas.
- Gabungkan sel prioritas yang bersebelahan menjadi kandidat zona deployment; gunakan H3 adjacency dan batas biaya.
- Kirim zona/target ke GIS-Routing melalui API/versioned GeoJSON untuk memperoleh jalur dan BOQ; gunakan rute aktual, bukan jarak lurus.
- Hasil: proposed service area, candidate ODP, jalur feeder/distribution, panjang kabel existing/new, BOQ draft dan export KMZ.
- Gate: network engineer meninjau hasil routing, kapasitas, akses dan standar engineering; tidak otomatis mengeksekusi konstruksi.

## 12. Tahap 8 — Intelligence

Integrasi data agregat sales, pelanggan aktif, survei permintaan, kompetitor berizin. Jika jumlah dan kualitas data memadai, bandingkan skor heuristik dengan supervised model untuk prediksi take rate aktual. Gunakan validasi spasial/temporal untuk mencegah leakage; evaluasi kalibrasi dan generalisasi. Tambahkan multi-tenant, audit dan data governance sesuai kebutuhan. Jangan memulai tahap ini tanpa data target yang memadai.

## 13. Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| Dataset internet pada resolusi lokal tidak tersedia | Jadikan opsional; MVP secara jujur adalah segmentasi potensi pasar berdasarkan proksi, bukan clustering perilaku pengguna internet |
| Lisensi data tidak mendukung produksi komersial | Data registry dan approval sebelum aktivasi; ganti dengan sumber berizin atau internal |
| Bangunan bukan rumah tangga | Label sesuai sumber; validasi sampel; pisahkan homepass dari bangunan |
| K-Means sensitif scaling / korelasi | Transformasi, scaler, evaluasi antarseed, analisis sensitivitas |
| Jalan, fiber dan POP tidak menjamin feasibility | Gunakan sebagai proksi, label jarak lurus dan butuh survei; routing tahap berikutnya |
| BPS agregat terlalu kasar | Tampilkan granularity; jangan interpolasi secara tidak berdasar; tidak dipakai pada feature jika tidak informatif |
| Data stale / tidak lengkap | Snapshot immutable, tanggal dan lineage, QA dan missing flag |
| Area target relatif kecil, cluster kurang stabil | Fit model regional, bukan per AOI kecil; dokumentasikan cluster tidak stabil |
| Kebocoran aset ISP | Isolasi proyek, kontrol akses, TLS, backup privat |

## 14. Definition of Done MVP

FiberGrowth dinyatakan MVP siap dipakai untuk **screening lokasi survei ekspansi FTTH** jika tahap 0–5 lolos seluruh gate, planner bisa memulai proyek baru tanpa coding, melakukan analisis sesuai mode, melihat ranking yang dapat dijelaskan, meninjau kualitas data, dan mengekspor hasil. Hasil dapat diulang dengan snapshot/model/bobot yang sama.

Keputusan investasi, desain jaringan, estimasi pelanggan dan homepass aktual tetap menunggu data ISP serta pengecekan lapangan.

## 15. Referensi teknis tambahan

- H3 resolution statistics: https://h3geo.org/docs/core-library/restable/
- OpenStreetMap licensing: https://www.openstreetmap.org/copyright
- geoBoundaries API: https://www.geoboundaries.org/api
- Dataset dan portal lainnya dicantumkan langsung pada data registry (Bagian 4).

**Keputusan desain awal yang perlu dikonfirmasi setelah audit:** pilot Boyolali sebelum Solo Raya, H3 res 8, single-ISP, K-Means core features tanpa ketergantungan pada data internet, dan default skor 70:30. Ini adalah baseline implementasi yang dapat direvisi berdasarkan cakupan data dan validasi lapangan.
