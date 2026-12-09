# KantinFT — Deployment Plan (Week 14)

## Tujuan dan status

Panduan reproduksi deployment final KantinFT pada AWS Academy Cloud Foundations Sandbox. Infrastruktur awal Week 12 berhasil diuji; aplikasi CRUD final kemudian di-deploy, diuji, dan di-deploy kembali untuk video. Resource dibersihkan setelah demo. Rancangan awal API Gateway dan DynamoDB disesuaikan karena batasan sandbox.

## Konfigurasi as-built

| Resource | Konfigurasi |
|---|---|
| Region | us-east-1 |
| S3 | kantinft-orders-2785 (nama contoh aktual; harus unik), general purpose, private, ACL disabled, Block Public Access, SSE-S3, versioning disabled |
| Lambda | KantinOrderFunction, Python 3.13, x86_64, 128 MB, ephemeral 512 MB, timeout 30 detik |
| Handler | src.lambda_function.lambda_handler |
| IAM | LabRole bawaan |
| Environment | BUCKET_NAME = nama bucket aktual |
| Function URL | Auth NONE, Buffered, CORS disabled |
| Networking | AWS-managed, tanpa custom VPC |
| CloudWatch | /aws/lambda/KantinOrderFunction |

## Persiapan lokal

Gunakan Python 3.13 dan PowerShell pada root repository. Aktifkan virtual environment, instal `requirements-dev.txt`, jalankan unit tests dan coverage seperti pada [README](../README.md). Jalankan ` .\scripts\package.ps1` untuk membuat `dist/kantinft-lambda.zip`. Script menyiapkan dependensi untuk runtime Linux x86_64 dan memaketkan direktori src. Pastikan ZIP memuat `src/__init__.py` dan `src/lambda_function.py` pada path yang benar.

## Langkah deployment

1. Start Lab, buka AWS Console, pilih us-east-1.
2. Buat bucket S3 dengan konfigurasi di atas. Jika nama tidak tersedia, pilih nama unik. Prefix `orders/` dibuat secara otomatis saat objek pertama ditulis.
3. Buat Lambda dari scratch dengan runtime dan LabRole sesuai tabel. Upload ZIP melalui Code → Upload from → .zip file.
4. Pada Runtime settings, ubah handler sesuai tabel. Pada General configuration, atur memory, ephemeral storage, dan timeout.
5. Pada Environment variables, tambahkan BUCKET_NAME. Jangan menyimpan access key atau secret key.
6. Pada Function URL, buat URL Auth NONE dan Buffered. Pastikan policy invocation sesuai konfigurasi yang diizinkan sandbox. Jangan publikasikan URL aktif; gunakan data dummy.
7. Import file collection dan environment dari `../postman/`. Isi base_url lokal dengan Function URL tanpa trailing slash; kosongkan ID dan cursor pengujian lama.
8. Jalankan GET /orders (200); POST /orders (201); GET detail (200). Periksa objek JSON dan log CloudWatch. Lanjutkan skenario pada [Testing Plan](testing-plan.md).

## Monitoring dan pengelolaan biaya

Periksa CloudWatch log stream untuk request_started, request_completed dan aws_service_error. Gunakan request ID untuk korelasi. Jalankan pengujian lokal sebelum membuka lab, hindari resource yang tidak dibutuhkan, dan pantau kredit. Tidak ada klaim biaya produksi atau ketersediaan permanen.

## Cleanup

Setelah menyimpan semua rekaman dan evidence, hapus Function URL dan Lambda function. Kosongkan lalu hapus bucket S3 khusus proyek. Hapus log group proyek jika diizinkan. Jangan hapus LabRole. Ambil bukti penghapusan dan klik End Lab. Jika penghapusan ditolak IAM, catat kendala dan akhiri sesi. Penghapusan bucket bersifat destruktif; pastikan tidak ada data yang masih diperlukan.

Resource sandbox bersifat sementara. URL baru dan bucket baru mungkin diperlukan pada sesi berikutnya. Jangan menganggap data bertahan setelah resource dihapus.
