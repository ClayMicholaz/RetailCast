# RetailCast

RetailCast adalah aplikasi web untuk mempelajari dan menguji prediksi penjualan mingguan per toko. Proyek ini menghubungkan pipeline machine learning, FastAPI, Supabase PostgreSQL, dan halaman Jinja2. `Weekly_Sales` dipakai sebagai proksi permintaan dalam USD.

## Implementation plan

1. Setup struktur aplikasi dan verifikasi dataset asli.
2. Bersihkan data, latih empat model pada split waktu, evaluasi, lalu simpan pipeline dan artefak.
3. Siapkan tabel Supabase PostgreSQL dan ORM.
4. Hubungkan service prediksi, endpoint JSON, dan halaman Jinja2.
5. Jalankan seed demo, tes, dan alur web.

## Kebutuhan

- Python 3.11 atau lebih baru
- Proyek Supabase dengan akses ke PostgreSQL
- Dataset Kaggle `Walmart_Sales.csv` di `data/Walmart_Sales.csv`
- Koneksi internet saat browser membuka CDN font, Tailwind, Chart.js, GSAP, Lenis, Three.js, dan anime.js

## Setup di Windows PowerShell

Jalankan dari root proyek:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

### Dataset

Dataset resmi proyek: [Walmart Sales di Kaggle](https://www.kaggle.com/datasets/mikhail1681/walmart-sales). Untuk CLI, siapkan autentikasi Kaggle lalu jalankan:

```powershell
New-Item -ItemType Directory -Force data
kaggle datasets download -d mikhail1681/walmart-sales -p data --unzip
```

Pastikan hasil ekstraksi bernama `data/Walmart_Sales.csv`. File CSV dibaca dengan tanggal `dd-mm-yyyy` (`dayfirst=True`); data sintetis tidak digunakan.

### Supabase

1. Buat proyek di Supabase, lalu buka **Connect** dan pilih **Transaction pooler**. Gunakan URI port `6543` untuk request serverless Vercel.
2. Salin URI database dan ganti placeholder di `.env` (dibuat dari `.env.example`). URL standar Supabase otomatis diarahkan ke Psycopg 3 oleh aplikasi. Jika password berisi karakter khusus, URL-encode karakter tersebut.
3. Di Supabase **SQL Editor**, buka `database/schema.sql`, salin isinya, lalu jalankan satu kali. Aplikasi tidak membuat tabel saat startup agar cold start Vercel tidak menjalankan DDL.
4. Untuk mengisi sembilan contoh prediksi, pastikan `.env` memakai URI Supabase dan jalankan `python scripts/seed_demo.py`.

Jangan gunakan `service_role` atau API key Supabase sebagai `DATABASE_URL`; variabel ini harus berisi URI PostgreSQL dari **Connect**.

### Training, demo, dan server

```powershell
python -m ml.train
python scripts/seed_demo.py
uvicorn app.main:app --reload
```

Buka [http://127.0.0.1:8000](http://127.0.0.1:8000). Dokumentasi API tersedia di `/docs`. Seed menulis sembilan skenario berdasarkan nilai toko terbaru di dataset dan dapat dijalankan ulang.

Untuk masuk ke aplikasi tanpa data demo, lewati perintah seed setelah menjalankan `database/schema.sql` di Supabase.

### Tes

Training harus dijalankan terlebih dahulu agar artefak model tersedia. Tes API menggunakan SQLite sementara, jadi tidak mengubah database Supabase:

```powershell
pytest
```

## Cara kerja model

- Tanggal diparse dan baris diurutkan berdasarkan `Date`, lalu `Store`.
- 80% minggu awal dipakai untuk train dan minggu sisanya untuk test. `TimeSeriesSplit` untuk pencarian hyperparameter juga menjaga batas minggu.
- Fitur: `Store` one-hot encoded; `Holiday_Flag`, cuaca, ekonomi, tahun, bulan, dan minggu kalender diproses di `ColumnTransformer` dalam pipeline yang sama dengan estimator.
- Kandidat: Linear Regression, Random Forest, XGBoost, dan LightGBM. Random Forest dan dua boosting model memakai pencarian acak kecil dengan validasi waktu.
- Model final dipilih otomatis berdasarkan RMSE test terendah, dengan R² sebagai pemecah seri.
- Ambang level permintaan per toko dihitung dari train saja. Estimasi rentang disajikan sebagai prediksi ± RMSE test; ini rentang sederhana, bukan interval statistik terkalibrasi.
- MAPE menggunakan nilai aktual absolut sebagai pembagi. Fitur prediksi tidak memasukkan promosi, stok, harga item, atau lag penjualan.

Hasil training disimpan di `ml/artifacts/`: pipeline `.joblib`, scorer inference portabel `runtime_model.json`, metrik kandidat, kepentingan fitur, nilai aktual/prediksi test, dan ringkasan data. Home serta form membaca jumlah, periode, statistik, dan skor dari artefak tersebut.

## Endpoint utama

| Metode | Path | Fungsi |
|---|---|---|
| `POST` | `/api/predictions` | Hitung prediksi dan simpan ke database |
| `GET` | `/api/predictions` | Daftar prediksi, filter, dan pagination |
| `GET` | `/api/predictions/{id}` | Baca satu prediksi |
| `DELETE` | `/api/predictions/{id}` | Hapus prediksi |
| `GET` | `/api/model-info` | Metrik, ringkasan dataset, serta data grafik |
| `GET` | `/api/stores/{id}/latest` | Isi otomatis kondisi terakhir dari toko |
| `GET` | `/api/history/export.csv` | Unduh riwayat sebagai CSV |
| `GET` | `/`, `/predict`, `/history`, `/contact` | Halaman server-rendered |

Input yang masih dalam batas tipe bisnis tetapi di luar rentang historis tetap dapat diproses dan akan diberi peringatan ekstrapolasi. `Store` dibatasi 1–45. Pesan API error menggunakan struktur `error.code`, `error.message`, dan `error.details`.

## Deploy ke Vercel

Vercel mendeteksi aplikasi FastAPI pada `app/main.py`; hubungkan repository ini sebagai proyek Vercel dengan root directory di folder proyek.

`requirements.txt` hanya berisi dependency runtime. Inference memakai scorer LightGBM yang diekspor ke JSON dan Python murni, jadi Function tidak memerlukan library sistem `libgomp.so.1`. Dependency training, server lokal, dan tes berada di `requirements-dev.txt`; Vercel mengecualikan dataset serta file development dari bundle.

Di **Project Settings → Environment Variables**, tambahkan:

- `DATABASE_URL`: URI **Transaction pooler** dari Supabase, dengan SSL (`sslmode=require`).
- `APP_ENV`: `production`.

Tambahkan variabel untuk Production, Preview, dan Development sesuai kebutuhan, lalu deploy. File `.env` lokal tidak ikut ke repository; masukkan `DATABASE_URL` sebagai environment variable di dashboard Vercel.

### Memindahkan data yang sudah ada

Untuk memulihkan snapshot `database/dump.sql` (skema dan sembilan prediksi demo) ke proyek Supabase yang masih kosong, jalankan `psql` menggunakan URI koneksi Direct atau Session pooler dari dashboard Supabase. Dalam jalur ini, jangan jalankan `schema.sql` atau seed terlebih dahulu. Untuk aplikasi Vercel tetap gunakan Transaction pooler. Jika database sumber memiliki data terbaru, buat dump baru dari database tersebut terlebih dahulu.

```powershell
psql "URI_KONEKSI_SUPABASE" -f database/dump.sql
```

## Struktur

```text
app/                 FastAPI, ORM, service, router, template, dan aset
data/                Dataset Walmart asli
database/            Skema dan snapshot PostgreSQL untuk migrasi
ml/                  Skrip training dan artefak model
scripts/             Seed demo
tests/               Tes service prediksi dan alur API CRUD
```

## Asumsi proyek

- Setiap baris merupakan satu toko pada satu minggu dan targetnya adalah `Weekly_Sales`.
- Pemisahan kronologis dilakukan pada tanggal global agar seluruh toko pada satu minggu berada di sisi split yang sama.
- Hari libur berasal dari `Holiday_Flag` di dataset, bukan kalender eksternal.
- Placeholder tim, NIM, kelas, dan dosen harus diganti di `app/config.py`.
- Prediksi tanggal di luar periode dataset tetap tersedia untuk demo, tetapi diberi peringatan karena merupakan ekstrapolasi.
