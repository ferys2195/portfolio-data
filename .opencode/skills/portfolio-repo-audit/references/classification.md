# Klasifikasi Repository

Gunakan urutan keputusan berikut. Berhenti pada aturan pertama yang cocok.

## Pohon keputusan

1. **Fork proyek pihak lain?** → `EXCLUDED` (kecuali pengguna meminta eksplisit).
2. **Diarsipkan dan tidak lagi relevan?** → `EXCLUDED` (legacy).
3. **Repo data/konfigurasi, bukan aplikasi?** → `EXCLUDED`.
   Contoh: `portfolio-data`, `ferys2195` (profil GitHub), `Dataset`.
4. **Materi belajar, submission kelas, latihan, atau contoh tutorial?** →
   `EXCLUDED`.
5. **Starter, boilerplate, template, atau tema pihak lain?** → `EXCLUDED`.
6. **Sudah menjadi bagian project yang ada?** → `MAPPED` atau `related`.
7. **Aplikasi/sistem/situs yang dibangun sendiri dan masih relevan?** →
   `CANDIDATE`.
8. **Ragu antara kandidat dan exclude?** → `NEEDS_REVIEW`, jelaskan alasannya.

Umur repo **bukan** alasan otomatis untuk exclude. Repo lama yang berupa
aplikasi nyata tetap kandidat; tandai sebagai legacy agar pengguna memutuskan.

## Kriteria CANDIDATE

Repo layak dipertimbangkan jika memenuhi sebagian besar:

- berupa aplikasi web, API, aplikasi Android, situs, tools, atau game;
- dibangun/dikembangkan sendiri, bukan sekadar clone;
- memiliki fungsi yang bisa dijelaskan (bukan eksperimen kosong);
- pernah atau masih dipakai, atau punya demo publik;
- menunjukkan kemampuan teknis yang relevan untuk portfolio.

Repo privat tetap kandidat. Jangan sertakan detail sensitif klien; deskripsi
dibuat generik dan tanpa `links.source`.

## Kriteria EXCLUDED

| Kategori | Contoh di akun ini | Alasan |
| --- | --- | --- |
| Fork | `mikhmonv3`, `dropify`, `gitignore`, `WebViewToPDF` | Bukan karya sendiri. |
| Submission kelas | `dicoding-submission-react-expert`, `Movie-Catalogue` | Tugas belajar, bukan produk. |
| Materi belajar | `Belajar-Pengembangan-Machine-Learning-Dicoding`, `laravel-graphql-docker` | Latihan, bukan aplikasi. |
| Dataset | `Dataset`, `Bike-Sharing-Analysis` | Data/analisis, bukan sistem. |
| Starter/boilerplate | `strapi-nextjs-starter`, `laravel-blog-boilerplate` | Kerangka, bukan produk. |
| Profil/config | `ferys2195`, `portfolio-data` | Bukan aplikasi portfolio. |
| Contoh Android | `Android-Notes-App`, `Android-Kaaba-Finder` | Sampel pembelajaran. |
| Eksperimen legacy | `Karni`, `desitrihapsaristyle` | Desain/eksperimen awal, bukan sistem. |

Daftar lengkap keputusan ada di `repo-map.json` (`status: excluded`). Jika
pengguna ingin memasukkan salah satunya, ubah statusnya menjadi `confirmed`
setelah entri dibuat.

## Repo pendukung vs project terpisah

Gunakan `status: related` bila repo adalah bagian dari project yang sudah ada dan
tidak perlu entri sendiri, misalnya:

- portal guru/orang tua dari website sekolah;
- backend/frontend dari satu sistem;
- aplikasi Android WebView dari sistem web yang sama.

Jadikan project terpisah bila:

- pengguna menganggapnya produk berbeda;
- punya pengguna/konteks/organisasi berbeda;
- fiturnya cukup besar dan berdiri sendiri.

Jika ragu, masukkan `NEEDS_REVIEW` dan tanyakan satu kali, lalu simpan
keputusannya di `repo-map.json`.

## Satu repo, beberapa project

Diizinkan. Contoh: `web-dpmptsp-kotim` bisa dipetakan ke project portal lama dan
portal rebuild. Catat kedua ID di `projects` dan beri `note` alasan pemetaan.

## Satu project, beberapa repo

Diizinkan. Contoh ekosistem sekolah: website utama, aplikasi manajemen, portal
guru, portal orang tua, dan aplikasi Android. Tentukan mana yang `confirmed` dan
mana yang `related`.

## Yang tidak boleh dilakukan

- Menambahkan repo hanya karena baru di-push.
- Menganggap repo sudah tercakup hanya karena nama mirip.
- Memasukkan fork dengan alasan "dimodifikasi" tanpa persetujuan pengguna.
- Menyalin deskripsi README mentah tanpa merapikan nilai produk.
- Menyebut teknologi yang tidak ada di manifest/README.
