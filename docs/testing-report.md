# KantinFT — Testing Report (Week 14)

## Ringkasan

Pengujian dilakukan secara lokal dan pada deployment AWS Academy Sandbox. Hasil berikut berasal dari pelaksanaan pengujian proyek sebelum cleanup, bukan eksekusi ulang saat dokumen ini dibuat.

| Metrik | Hasil |
|---|---|
| Unit tests | 98 lulus |
| Coverage total | 97% |
| Postman requests dipilih | 31 |
| Automated assertions | 109 lulus, 0 gagal |
| Iterasi runner | 1 |
| Durasi runner | 16,258 detik |
| Rata-rata respons | 445 ms (satu run, bukan benchmark) |

## Coverage lokal

| Modul | Coverage |
|---|---|
| database.py | 100% |
| lambda_function.py | 98% |
| logger.py | 100% |
| order_service.py | 94% |
| validators.py | 98% |

Unit tests menggunakan mocking untuk layanan AWS; hasilnya tidak menggantikan pengujian integrasi.

## Hasil pengujian integrasi

| Skenario | Hasil aktual yang dilaporkan | Status |
|---|---|---|
| Lifecycle | Pesanan dibuat, dibaca, dan diperbarui hingga COMPLETED | Lulus |
| Cancellation/deletion | Pesanan PENDING dibatalkan dan dihapus; GET berikutnya 404 | Lulus |
| Validation | Input tidak valid ditolak, termasuk body berlebih (413) | Lulus |
| Business rules | Perubahan detail, transisi tidak valid, dan penghapusan pesanan aktif ditolak | Lulus |
| Pagination/error handling | Halaman lanjutan dan respons kesalahan sesuai skenario runner | Lulus |
| Persistence | JSON tersimpan di S3; GET detail tetap berhasil setelah perubahan konfigurasi timeout Lambda | Lulus |
| Security | Bucket private, SSE-S3, LabRole; akses anonim langsung ke objek menghasilkan AccessDenied | Lulus |
| Failure/recovery | Nama bucket tidak valid menghasilkan 500 dan aws_service_error; pemulihan konfigurasi menghasilkan 200 dengan data tetap tersedia | Lulus |

## Bukti pengujian

Lokasi berikut mengikuti struktur evidence final yang disiapkan untuk pengumpulan. Pastikan semua file tersedia pada ZIP dan GitHub sebelum submit.

| Kategori | Lokasi |
|---|---|
| Persiapan deployment | [deployment-preparation](../evidence/deployment-preparation/) |
| Unit tests dan coverage | [local-testing](../evidence/local-testing/) |
| Konfigurasi AWS | [deployment](../evidence/deployment/) |
| CRUD, validation, runner | [functionality](../evidence/functionality/) |
| Persistensi | [persistence](../evidence/persistence/) |
| Keamanan | [security](../evidence/security/) |
| Failure/recovery | [failure-recovery](../evidence/failure-recovery/) |
| Cleanup | [cleanup](../evidence/cleanup/) |

## Analisis dan keterbatasan

Hasil menunjukkan fungsi utama prototipe berjalan pada skenario yang diuji. Conditional writes dan HTTP 409 membantu menangani konflik, tetapi tidak membuktikan transaksi lintas objek atau seluruh skenario concurrency pada AWS. Failure/recovery menguji kesalahan konfigurasi storage dan pemulihan manual, bukan failover otomatis atau disaster recovery. Akses anonim S3 ditolak, tetapi API tetap publik karena Auth NONE; autentikasi dan otorisasi aplikasi belum tersedia. Tidak dilakukan load test produksi. Data tidak dijamin bertahan setelah bucket dihapus atau sesi sandbox berakhir.

## Kesimpulan

KantinFT memenuhi skenario utama pengujian yang dilaporkan: CRUD, validasi, aturan bisnis, persistensi, keamanan penyimpanan dasar, dan pemulihan konfigurasi. Setelah demo, resource dibersihkan dan sesi lab diakhiri. Bukti pengujian dan rekaman menjadi dokumentasi deployment yang telah dilakukan.
