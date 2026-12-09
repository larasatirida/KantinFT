# KantinFT — Testing Plan (Week 14)

## Tujuan dan lingkungan

Memverifikasi fungsionalitas, persistensi, keamanan dasar, serta failure/recovery pada AWS Academy Cloud Foundations Sandbox, us-east-1. Pengujian lokal memakai unittest, mocking dan coverage; pengujian integrasi memakai Postman, S3 Console dan CloudWatch.

## Skenario dan kriteria penerimaan

| Kategori | Skenario | Kriteria |
|---|---|---|
| Local | Unit tests handler, service, validator, database, logger | Semua lulus; coverage dilaporkan |
| Lifecycle | POST, GET list/detail, PUT PROCESSING → READY → COMPLETED | 201/200; data dan status sesuai |
| Cancellation | Buat PENDING, batalkan, hapus, GET detail | 201/200/200/404 |
| Validation | Field hilang/asing, quantity invalid, JSON malformed, pickup time invalid, manipulasi total, body >16 KiB | 400 atau 413 sesuai kasus |
| Business rules | Ubah detail, lompati status, hapus pesanan aktif, ubah status terminal | 400 |
| Pagination | Limit valid, next cursor, limit/cursor invalid | 200 untuk valid; 400 untuk invalid |
| Error handling | Endpoint/ID tidak ditemukan, UUID invalid, method tidak didukung, konflik | 404/400/405/409 sesuai kasus; konflik juga diuji melalui mocking |
| Persistence | Cocokkan JSON S3 dengan API; ubah timeout Lambda sementara lalu baca kembali | Data tetap tersedia dan sesuai |
| Security | Periksa Block Public Access, SSE-S3, LabRole, akses Object URL anonim | AccessDenied untuk akses langsung S3 |
| Failure/recovery | Ubah BUCKET_NAME menjadi nama bucket tidak valid, panggil API, periksa log, pulihkan konfigurasi | 200 → 500 → 200, data tetap tersedia |

## Prosedur

1. Jalankan unit tests dan coverage sebelum deployment.
2. Deploy aplikasi sesuai [Deployment Plan](deployment-plan.md).
3. Import Postman collection dan environment. Jalankan skenario otomatis dengan data dummy; pisahkan dua request manual failure/recovery dari runner.
4. Periksa objek S3, konfigurasi keamanan, dan log. Untuk failure/recovery, simpan nama bucket benar sebelum mengubahnya dan pulihkan segera setelah pengujian.
5. Simpan evidence pada direktori root `evidence/` berdasarkan kategori: deployment-preparation, local-testing, deployment, functionality, persistence, security, failure-recovery, cleanup.
6. Catat hasil aktual pada [Testing Report](testing-report.md). Sensor informasi sensitif sebelum publikasi.

## Batasan

Pengujian tidak membuktikan kesiapan produksi, autentikasi pengguna, ketahanan terhadap semua jenis kegagalan, atau performa pada beban tinggi. Auth NONE hanya digunakan untuk prototipe. Persistensi berlaku selama bucket tersedia; End Lab atau penghapusan resource dapat menghilangkan data.
