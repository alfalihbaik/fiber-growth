# FiberGrowth — FTTH Expansion Intelligence

FiberGrowth membantu tim perencanaan ISP memilih wilayah yang perlu disurvei lebih dulu untuk ekspansi jaringan *Fiber to the Home* (FTTH). Pengguna dapat melihat potensi pasar di peta, mengukur kedekatan dengan jaringan yang sudah ada, lalu mengekspor daftar prioritas beserta alasan setiap peringkat.

**Status pilot Boyolali · 26 Desember 2026** — Aplikasi siap untuk demonstrasi lokal dan audit data. Dari 1.787 sel H3, hanya 803 yang memenuhi syarat analisis. Cakupan bangunan masih perlu diverifikasi. Gunakan hasilnya untuk menyusun kandidat survei. Keputusan pembangunan tetap memerlukan pemeriksaan lapangan, kapasitas jaringan, izin, dan biaya.

[Panduan data](docs/DATA.md) · [Laporan dan reproduksi pilot](docs/PILOT.md) · [Spesifikasi produk](docs/PRD.md)

## Menjalankan aplikasi

Gunakan Python 3.11 atau 3.12. Dari direktori utama repository, jalankan perintah berikut di macOS atau Linux.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Buka [localhost:8501](http://localhost:8501). Alternatif untuk demo lokal, jalankan `docker compose up --build`. Konfigurasi Docker saat ini belum menyediakan database atau autentikasi.

### Mencoba analisis

1. **Pilih sumber data.** Di Streamlit Cloud maupun lokal, pilih **Pilot Boyolali (H3)** untuk langsung melihat 1.787 sel tanpa unggahan. [CSV dan laporan QA](data/pilot/) tersedia di repository. Pilih **Demo UAS (18 kecamatan)** untuk data contoh atau **Unggah CSV H3** untuk hasil [pipeline sendiri](docs/DATA.md). Data mentah dan hasil kerja di `data/processed/` tetap di luar Git.
2. **Pilih mode.** Gunakan **Greenfield** untuk melihat potensi pasar tanpa aset. Untuk **Existing-network**, unggah GeoJSON WGS84 yang memuat jalur fiber atau titik POP/OLT yang boleh dipertimbangkan. Atur radius dan bobot pasar.
3. **Tinjau hasil.** Buka **Peta & ranking** untuk melihat lokasi dan alasan peringkat. Tab **Evaluasi model** menampilkan metrik dan profil cluster. Filter hanya mengubah tampilan dan baris yang diekspor. Model dan peringkat global tetap mengacu pada data lengkap yang dianalisis.
4. **Ekspor hasil.** Di tab **Data & export**, unduh CSV, Excel, atau GeoJSON khusus mode H3.

### Contoh jaringan Boyolali

Untuk mencoba Existing-network, gunakan [GeoJSON simulasi](data/examples/Boyolali_Dummy_Existing.geojson). Versi [KML](data/examples/Boyolali_Dummy_Existing.kml) dan [KMZ](data/examples/Boyolali_Dummy_Existing.kmz) tersedia untuk Google Earth. Aplikasi saat ini hanya menerima unggahan aset dalam format GeoJSON.

Contoh ini memuat **5 POP dan 4 segmen fiber fiktif** sepanjang 32,51 km. Pada data pilot Boyolali dengan radius 3.000 meter, 206 dari 803 sel memenuhi syarat jarak. Angka ini menunjukkan hasil simulasi jangkauan analisis. Jalur tersebut belum mengikuti rute konstruksi.

## Cara kerja

```mermaid
flowchart TD
    A["Populasi, bangunan, jalan dan batas wilayah"] --> B["Validasi dan agregasi ke H3"]
    B --> C["Seleksi sel dengan data memadai"]
    C --> D["K-Means"]
    C --> E["Skor pasar"]
    F["Aset ISP opsional"] --> G["Jarak dan skor jaringan"]
    E --> H["Peringkat survei"]
    G -->|Existing-network| H
    D --> I["Profil wilayah"]
    I --> J["Peta, tabel dan ekspor"]
    H --> J
```

### 1. Menggabungkan data geografis

| Data | Sumber pilot | Kegunaan |
|---|---|---|
| Populasi | WorldPop 2025 R2025A alpha | Estimasi jumlah dan kepadatan penduduk |
| Bangunan | OpenStreetMap (OSM) | Jumlah dan kepadatan bangunan terpetakan |
| Jalan | OSM | Panjang jalan per km² sebagai indikator aksesibilitas |
| Batas wilayah | OSM, relasi Boyolali 9687052 | Menentukan bagian sel yang masuk wilayah analisis |
| Penduduk kabupaten | BPS Boyolali 2025 | Pembanding jumlah penduduk agregat |
| Jaringan | GeoJSON milik ISP atau contoh simulasi | Jarak ke aset terdekat |

Pipeline membagi wilayah menjadi heksagon **H3 resolusi 8** dengan luas rata-rata global sekitar 0,737 km². Luas aktual dihitung per sel. Di tepi wilayah, perhitungan menggunakan bagian sel yang beririsan dengan batas wilayah, meskipun peta dan ekspor masih menampilkan heksagon penuh.

Jumlah penduduk dihitung menurut proporsi luas piksel raster yang masuk ke setiap sel. Setiap bangunan OSM yang sudah dideduplikasi diwakili satu titik dan dihitung sekali. Panjang jalan dihitung setelah dipotong pada batas sel. Pengukuran luas dan jarak pilot menggunakan UTM 49S.

Pilot mengecualikan sel dengan cakupan raster populasi di bawah 80%, irisan wilayah di bawah 20%, atau data inti yang tidak memadai. Sel tanpa titik bangunan OSM dianggap belum teramati. Jumlah bangunan mencakup bangunan nonhunian sehingga tidak dapat langsung digunakan sebagai jumlah rumah, *homepass*, atau pelanggan.

### 2. Mengelompokkan karakteristik wilayah

K-Means menggunakan kepadatan penduduk, kepadatan bangunan, dan kepadatan jalan. Aplikasi menerapkan transformasi `log1p` dan `StandardScaler`, lalu menguji 2 hingga 6 cluster jika sampel mencukupi. Konfigurasi awal menggunakan `random_state=42` dan `n_init=20`.

Aplikasi memilih Silhouette tertinggi, kemudian Davies–Bouldin Index (DBI) terendah jika nilainya sama. Inertia ditampilkan untuk meninjau perubahan antarjumlah cluster. **Nomor cluster menunjukkan kelompok wilayah dengan karakteristik serupa.** Peringkat survei dihitung terpisah agar bisa menyesuaikan kondisi jaringan tiap ISP.

### 3. Menghitung potensi pasar

Untuk data H3, setiap indikator dikonversi menjadi peringkat persentil dalam kumpulan sel yang lolos validasi. Nilai yang sama mendapat peringkat rata-rata. Skor pasar merupakan jumlah persentil pada skala 0–100 yang dikalikan bobot berikut.

| Indikator | Bobot |
|---|---:|
| Estimasi penduduk | 35% |
| Jumlah bangunan | 35% |
| Kepadatan penduduk | 20% |
| Kepadatan jalan | 10% |

Skor ini menunjukkan posisi relatif wilayah dalam data yang dianalisis. Skor 80 tidak berarti peluang berlangganan 80%. Demo kecamatan menggunakan indikator dan bobot tersendiri.

### 4. Memperhitungkan jaringan existing

Pada **Greenfield**, skor akhir sama dengan skor pasar. Pada **Existing-network**, aplikasi mengukur jarak lurus dari titik perwakilan sel ke aset terdekat. Sel di luar radius tidak mendapat peringkat. Jarak lurus hanya perkiraan kedekatan aset dan belum memperhitungkan panjang rute kabel atau kapasitas yang tersedia.

Dengan radius awal 3.000 meter dan bobot pasar 70%, perhitungannya sebagai berikut.

- Skor jaringan = 100 × maks(0, 1 − jarak dalam meter / radius dalam meter)
- Skor akhir = 0,70 × skor pasar + 0,30 × skor jaringan

| Contoh wilayah | Skor pasar | Jarak aset | Skor jaringan | Skor akhir |
|---|---:|---:|---:|---:|
| A | 90 | 300 m | 90 | **90** |
| B | 95 | 1.500 m | 50 | 81,5 |
| C | 80 | 600 m | 80 | 80 |
| D | 98 | 4.000 m | 0 | Di luar radius |

Wilayah A menempati peringkat pertama karena lebih dekat dengan aset dibandingkan B. Wilayah D memiliki skor pasar tertinggi, tetapi jaraknya melebihi radius yang dipilih.

### 5. Membaca peta prioritas

| Warna pada peta OpenStreetMap | Kategori | Posisi di antara sel yang diranking |
|---|---|---|
| Hijau | Prioritas survei | 20% teratas |
| Kuning | Menengah | Setelah kelompok teratas hingga 50% |
| Oranye | Rendah | Sisa peringkat |
| Abu-abu | Tidak diranking | Data tidak cukup atau di luar radius |

## Hasil pilot Boyolali

| Indikator | Hasil |
|---|---:|
| Luas wilayah analisis | 1.096,47 km² |
| Total sel H3 | 1.787 |
| Sel masuk model | 803 (44,9%) |
| Sel dikecualikan | 984 |
| Estimasi penduduk WorldPop | 1.129.201 jiwa |
| Penduduk BPS 2025 | 1.109.332 jiwa |
| Selisih terhadap BPS | +1,79% |
| Bangunan OSM terpetakan | 162.467 |
| Fitur jalan terpilih | 28.239 |
| Selisih total populasi H3 terhadap perhitungan langsung raster | +0,0099% |

Raster bangunan WorldPop Google BCB menghasilkan nol di seluruh potongan Boyolali sehingga pilot menggunakan bangunan OSM. Kelengkapan pemetaan antardaerah dapat berbeda. Wilayah yang kurang terpetakan berisiko kurang terwakili dalam hasil.

| Jumlah cluster | Silhouette | DBI | Inertia |
|---:|---:|---:|---:|
| **2** | **0,3455** | 1,0820 | 1.433,27 |
| 3 | 0,3402 | 1,0288 | 1.068,03 |
| 4 | 0,3146 | **0,9716** | 827,01 |
| 5 | 0,2953 | 1,0181 | 712,61 |
| 6 | 0,2689 | 1,0638 | 628,05 |

Model memilih **dua cluster** berisi 448 dan 355 sel. Median kepadatan penduduk masing-masing sekitar 1.051 dan 2.132 jiwa/km². Hasil pengelompokan konsisten pada lima seed, tetapi Silhouette untuk dua dan tiga cluster berdekatan. Validasi lapangan tetap diperlukan untuk menilai kegunaan peringkat survei.

## Teknologi dan pengujian

| Komponen | Teknologi |
|---|---|
| Aplikasi dan peta | Python, Streamlit, Folium, OpenStreetMap |
| Analisis spasial | H3, GeoPandas, Shapely, PyProj, Rasterio |
| Pengolahan data dan model | Pandas, NumPy, scikit-learn |
| Persiapan ekstrak OSM | osmium CLI |

Jalankan tes dari direktori utama setelah menginstal dependensi.

```sh
python -m unittest discover -s tests -v
```

Pada audit 26 Desember 2026, **14 tes lulus**. Pemeriksaan browser mencakup tampilan peta, filter, dan kesesuaian hasil ekspor CSV, Excel, serta GeoJSON. Lihat [laporan pilot](docs/PILOT.md) untuk pemeriksaan 30 sel, pengujian stabilitas, dan batasan hasil. [Notebook UAS awal](docs/legacy_prepare_data_colab.ipynb) disimpan sebagai referensi akademik.

## Rencana pengembangan

- [x] Demo kecamatan, pipeline H3, evaluasi K-Means, dua mode analisis, dan ekspor.
- [x] Uji pilot Boyolali dengan data aktual dan jaringan simulasi.
- [ ] Verifikasi cakupan bangunan, batas administrasi, dan jalan dengan sumber pembanding.
- [ ] Uji penerimaan bersama tim perencanaan ISP menggunakan aset berizin dan survei lapangan.
- [ ] Tambahkan unggahan KML/KMZ, sinkronisasi peta dan tabel, lalu perluas ke Solo Raya setelah pilot lolos.
- [ ] Siapkan PostGIS, FastAPI, React, autentikasi, isolasi proyek, pemrosesan latar belakang, dan deployment produksi.
- [ ] Kembangkan estimasi homepass, biaya, ROI, dan integrasi GIS-Routing setelah tersedia data kalibrasi.

Data pilot menggunakan WorldPop, University of Southampton, dan © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) di bawah ODbL untuk data OSM. Rincian sumber dan ketentuan penggunaan tersedia di [dokumentasi data](docs/DATA.md) dan [laporan pilot](docs/PILOT.md).
