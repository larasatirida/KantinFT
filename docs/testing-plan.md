# KantinFT Testing Plan

## 1. Objective

Pengujian dilakukan untuk memastikan aplikasi KantinFT dapat berjalan pada lingkungan AWS, memenuhi kebutuhan fungsional, menyimpan data secara persisten, menerapkan keamanan dasar, serta menangani kegagalan dan pemulihan layanan.

## 2. Testing Environment

- Cloud platform: AWS Academy Learner Lab
- Region: us-east-1
- Compute: AWS Lambda, Python 3.13
- API access: Lambda Function URL
- Storage: Amazon S3
- Monitoring: Amazon CloudWatch
- API testing tool: Postman
- Local testing: Python unittest dan coverage

## 3. Testing Scope

| Category           | Testing Scope                                                                      |
| ------------------ | ---------------------------------------------------------------------------------- |
| Local Testing      | Unit testing, mocking, code coverage                                               |
| Functionality      | CRUD, status transitions, input validation, pagination, error handling             |
| Persistence        | Penyimpanan, pembacaan, perubahan, dan penghapusan objek S3                        |
| Security           | Private bucket, encryption, IAM role, HTTPS, input validation                      |
| Failure & Recovery | Configuration failure, error logging, configuration restoration, data verification |

## 4. Testing Strategy

Pengujian lokal dilakukan sebelum deployment menggunakan unittest dengan mocking terhadap layanan AWS. Pengujian integrasi dilakukan setelah deployment menggunakan Postman Collection dan automated assertions.

Pengujian persistence dan security dilakukan melalui kombinasi API request dan pemeriksaan konfigurasi AWS Console. Pengujian failure and recovery dilakukan secara terkontrol dengan menghapus sementara environment variable BUCKET_NAME, kemudian mengembalikan konfigurasi tersebut tanpa menghapus data pada S3.

## 5. Acceptance Criteria

- Seluruh operasi CRUD utama berhasil.
- Input tidak valid ditolak dengan HTTP status yang sesuai.
- Perubahan status mengikuti business rules.
- Data tersimpan secara persisten selama resource AWS tersedia.
- Bucket S3 tidak dapat diakses secara anonim.
- Error tercatat pada Amazon CloudWatch.
- Aplikasi kembali berfungsi setelah konfigurasi dipulihkan.
- Tidak terdapat hardcoded credentials pada repository.

## 6. Testing Evidence

Seluruh bukti pengujian disimpan pada direktori docs/evidence/week-14/ berdasarkan kategori pengujian. Hasil aktual pengujian akan didokumentasikan setelah deployment.

## 7. Limitations

KantinFT merupakan prototype serverless dengan Lambda Function URL yang menggunakan AuthType NONE. Autentikasi pengguna dan role-based authorization pada tingkat aplikasi belum diimplementasikan. Seluruh pengujian menggunakan data dummy.

Persistence berlaku selama resource S3 tersedia. Penghapusan resource atau berakhirnya sesi sandbox dapat menyebabkan data terhapus.
