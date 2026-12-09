# KantinFT

**Serverless Campus Canteen Ordering System on AWS**

KantinFT merupakan prototipe sistem pemesanan makanan kantin Fakultas Teknik UGM. Mahasiswa dapat memesan makanan sebelum waktu pengambilan dan mengambilnya langsung di kantin. Implementasi berfokus pada backend API pengelolaan pesanan; antarmuka pengguna, autentikasi, pembayaran, dan katalog menu berada di luar ruang lingkup.

## Tautan Proyek

- [GitHub Repository](https://github.com/larasatirida/KantinFT)
- Video demo: **[TAUTAN_VIDEO_DEMO](https://youtu.be/O5N7ggxsOII)**

Video mencakup demonstrasi API melalui Postman, walkthrough AWS Console, arsitektur, pengujian, dan trade-offs.

## Informasi Proyek

| Aspek             | Keterangan                                                          |
| ----------------- | ------------------------------------------------------------------- |
| Track             | C — Serverless / Simple Orders                                      |
| Runtime           | Python 3.13, x86_64                                                 |
| Compute           | AWS Lambda                                                          |
| HTTP endpoint     | Lambda Function URL                                                 |
| Storage           | Amazon S3                                                           |
| Access management | AWS IAM (LabRole)                                                   |
| Monitoring        | Amazon CloudWatch                                                   |
| Region            | us-east-1                                                           |
| Lingkungan        | AWS Academy Cloud Foundations Sandbox                               |
| Status            | Deployment dan pengujian selesai; resource dibersihkan setelah demo |

## Arsitektur Sistem

![Arsitektur KantinFT](docs/KantinFT.drawio.png)

Client (Postman/curl) mengirim HTTPS request melalui Lambda Function URL. Lambda melakukan routing, validasi, dan logika bisnis, kemudian mengakses S3 melalui boto3 menggunakan LabRole. Respons dikembalikan sebagai JSON. CloudWatch menyimpan structured logs yang mencakup request ID, status code, dan durasi. Sistem menggunakan AWS-managed networking tanpa custom VPC.

| Layanan             | Alasan pemilihan dan trade-off                                                                                                            |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| AWS Lambda          | Tidak perlu mengelola server; kapasitas menyesuaikan permintaan, tetapi terdapat potensi cold start dan batas waktu eksekusi.             |
| Lambda Function URL | Endpoint HTTPS sederhana tanpa API Gateway; fitur pengelolaan API lebih terbatas.                                                         |
| Amazon S3           | Penyimpanan JSON persisten dan sederhana untuk prototipe; query, indeks, dan transaksi lintas objek terbatas.                             |
| IAM LabRole         | Menggunakan role bawaan sandbox tanpa hardcoded credentials; izin mengikuti batasan lab, bukan kebijakan least privilege khusus aplikasi. |
| CloudWatch          | Monitoring dan debugging terpusat; penyimpanan log dapat menimbulkan biaya.                                                               |

Rancangan awal menggunakan API Gateway dan DynamoDB. Keterbatasan layanan sandbox dan penolakan izin pembuatan tabel DynamoDB menyebabkan penyesuaian arsitektur. [Bukti penolakan izin](evidence/01-dynamodb-access-denied.png).

## Model Data

Satu pesanan disimpan sebagai satu objek JSON dengan key `orders/{order_id}.json` pada private S3 bucket. S3 merupakan object storage, bukan database relasional atau NoSQL.

| Atribut                | Tipe    | Keterangan                             |
| ---------------------- | ------- | -------------------------------------- |
| order_id               | String  | UUID otomatis                          |
| customer_name          | String  | Nama pemesan                           |
| tenant_name            | String  | Nama tenant                            |
| food_name              | String  | Nama makanan                           |
| quantity               | Integer | Jumlah makanan, 1–50                   |
| unit_price             | Integer | Harga satuan rupiah, 1–1.000.000       |
| total_price            | Integer | quantity × unit_price, dihitung server |
| pickup_time            | String  | ISO 8601 dengan zona waktu             |
| status                 | String  | Status pesanan                         |
| created_at, updated_at | String  | Timestamp otomatis UTC                 |

## API Endpoints

| Method | Endpoint       | Operasi                 | S3 operation             | Sukses |
| ------ | -------------- | ----------------------- | ------------------------ | ------ |
| POST   | `/orders`      | Buat pesanan            | PutObject                | 201    |
| GET    | `/orders`      | Daftar pesanan          | ListObjectsV2, GetObject | 200    |
| GET    | `/orders/{id}` | Detail pesanan          | GetObject                | 200    |
| PUT    | `/orders/{id}` | Ubah status saja        | GetObject, PutObject     | 200    |
| DELETE | `/orders/{id}` | Hapus pesanan CANCELLED | GetObject, DeleteObject  | 200    |

Contoh body POST (data dummy):

```json
{
  "customer_name": "Mahasiswa Test",
  "tenant_name": "Kantin FT",
  "food_name": "Nasi Ayam",
  "quantity": 2,
  "unit_price": 15000,
  "pickup_time": "2026-12-10T12:00:00+07:00"
}
```

Contoh body PUT: `{"status":"PROCESSING"}`. PUT pada prototipe ini digunakan sebagai pembaruan status, bukan penggantian seluruh representasi pesanan.

GET `/orders?limit=20` mendukung cursor pagination (default 20, rentang 1–100). Gunakan `pagination.next_cursor` sebagai parameter `cursor` pada request berikutnya jika `has_more` bernilai true. Cursor bersifat opaque; hasil tidak dijamin terurut berdasarkan waktu pembuatan.

| HTTP status | Makna                                       |
| ----------- | ------------------------------------------- |
| 200         | Operasi berhasil                            |
| 201         | Pesanan dibuat                              |
| 400         | Input atau aturan bisnis tidak valid        |
| 404         | Pesanan atau endpoint tidak ditemukan       |
| 405         | HTTP method tidak didukung                  |
| 409         | Konflik perubahan data                      |
| 413         | Request body melebihi 16 KiB                |
| 500         | Kesalahan internal atau layanan penyimpanan |

## Aturan Bisnis dan Integritas Data

```mermaid
flowchart LR
    P[PENDING] --> R[PROCESSING] --> A[READY] --> C[COMPLETED]
    P --> X[CANCELLED] --> D[DELETE]
```

- Satu pesanan memuat satu jenis makanan dari satu tenant.
- Detail pesanan tidak dapat diubah setelah dibuat; hanya status yang dapat diperbarui.
- Total harga dihitung server; harga satuan masih berasal dari client karena katalog belum tersedia.
- Pembatalan hanya dari PENDING; penghapusan hanya untuk CANCELLED.
- COMPLETED dan CANCELLED merupakan status terminal. Pengulangan status yang sama tidak mengubah data.
- Field asing, teks kosong atau lebih dari 100 karakter, angka di luar batas, UUID tidak valid, dan waktu tanpa zona waktu ditolak sesuai konteks request.
- Conditional writes menggunakan ETag untuk mengurangi risiko lost update; konflik dikembalikan sebagai HTTP 409. Mekanisme ini bukan transaksi lintas objek.

## Struktur Repository

| Path                   | Isi                                                      |
| ---------------------- | -------------------------------------------------------- |
| `src/`                 | Handler, service, konfigurasi storage, validator, logger |
| `tests/`               | Unit tests                                               |
| `docs/`                | Arsitektur, design brief, deployment dan testing         |
| `evidence/`            | Bukti konfigurasi, pengujian dan cleanup                 |
| `postman/`             | Collection dan environment template                      |
| `scripts/package.ps1`  | Otomasi packaging Lambda                                 |
| `requirements.txt`     | Dependensi runtime                                       |
| `requirements-dev.txt` | Dependensi pengembangan dan testing                      |

## Setup Lokal dan Deployment

Prasyarat: Python 3.13, PowerShell, Git, Postman, serta sesi AWS Academy Sandbox aktif.

```powershell
git clone https://github.com/larasatirida/KantinFT.git
cd KantinFT
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m coverage run --branch -m unittest discover -s tests
python -m coverage report -m
.\scripts\package.ps1
```

1. Buat general purpose S3 bucket private di us-east-1, Block Public Access aktif, SSE-S3, versioning nonaktif.
2. Buat `KantinOrderFunction` dengan Python 3.13, x86_64, LabRole, memory 128 MB, ephemeral storage 512 MB, timeout 30 detik.
3. Upload `dist/kantinft-lambda.zip`; set handler `src.lambda_function.lambda_handler`.
4. Set environment variable `BUCKET_NAME` sesuai bucket aktual.
5. Buat Function URL dengan Auth NONE, Buffered, CORS nonaktif. Gunakan hanya data dummy.
6. Import collection dan environment dari `postman/`, isi `base_url` secara lokal dengan URL baru tanpa trailing slash.
7. Jalankan GET `/orders` untuk smoke test, lanjutkan pengujian CRUD dan periksa CloudWatch.

Panduan lengkap: [Deployment Plan](docs/deployment-plan.md).

## Hasil Pengujian

| Pengujian        | Hasil                                                                   |
| ---------------- | ----------------------------------------------------------------------- |
| Unit tests       | 98/98 lulus                                                             |
| Code coverage    | 97%                                                                     |
| Postman Runner   | 109/109 assertions lulus, 31 request dipilih, 0 gagal                   |
| Persistence      | Data tetap tersedia setelah perubahan konfigurasi Lambda                |
| Security         | Akses anonim langsung ke objek S3 ditolak                               |
| Failure/recovery | HTTP 200 → 500 → 200; data tetap tersedia setelah pemulihan konfigurasi |

Hasil berasal dari sesi pengujian proyek, bukan benchmark produksi. Dua request failure/recovery dijalankan secara manual di luar runner otomatis.

- [Testing Plan](docs/testing-plan.md)
- [Testing Report](docs/testing-report.md)
- [Evidence](evidence/)

## Keamanan dan Batasan

S3 menggunakan Block Public Access dan SSE-S3. Komunikasi API menggunakan HTTPS; kredensial AWS tidak diperlukan dalam source code karena Lambda memakai LabRole. Function URL menggunakan Auth NONE sehingga siapa pun yang mengetahui URL aktif dapat memanggil API. Tidak ada autentikasi atau otorisasi pengguna pada tingkat aplikasi; gunakan data dummy saja. Harga satuan belum diverifikasi terhadap katalog, waktu pickup belum diperiksa apakah berada di masa depan, dan S3 tidak menyediakan transaksi lintas objek. Pengembangan berikutnya dapat menggunakan API Gateway, autentikasi, dan database yang mendukung query sesuai kebutuhan.

## Cleanup dan Status Akhir

Setelah evidence dan video disimpan, hapus Function URL, Lambda function, seluruh objek dan bucket S3 khusus proyek, serta CloudWatch log group `/aws/lambda/KantinOrderFunction`. Jangan hapus LabRole bawaan. Akhiri sesi melalui End Lab. Jika izin sandbox menolak penghapusan, dokumentasikan kendala dan akhiri sesi.

Cleanup telah dilakukan setelah rekaman demo berdasarkan pelaksanaan proyek. Endpoint tidak lagi ditujukan untuk akses langsung; untuk mencoba kembali, lakukan deployment pada sesi baru. Persistensi berlaku selama bucket tersedia, bukan setelah penghapusan resource.

## Dokumentasi

- [Diagram Arsitektur](docs/KantinFT.drawio.png)
- [Design Brief awal (Week 12)](docs/kantinft-design-brief.pdf)
- [Deployment Plan](docs/deployment-plan.md)
- [Testing Plan](docs/testing-plan.md)
- [Testing Report](docs/testing-report.md)
- [Evidence](evidence/)
