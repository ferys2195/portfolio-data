# Template Entri Bilingual

Gunakan template ini setelah kandidat disetujui. Entri **wajib** dibuat untuk
`lang/id/projects.json` dan `lang/en/projects.json`, lalu root `projects.json`
disalin dari versi EN.

## Template ID

```json
{
  "id": 18,
  "name": "Nama Project",
  "projectType": "personal",
  "image": "https://ik.imagekit.io/mafhi/portfolio/<slug>.png",
  "category": "GIS & Pemetaan",
  "organization": "",
  "period": "2026",
  "description": "Deskripsi profesional 1-2 kalimat: masalah yang diselesaikan dan nilai aplikasi.",
  "highlights": [
    "Fitur teknis utama atau dampak fungsional 1",
    "Fitur teknis utama atau dampak fungsional 2",
    "Fitur teknis utama atau dampak fungsional 3"
  ],
  "tech": [
    "Next.js 16",
    "React 19",
    "TypeScript"
  ],
  "links": {
    "demo": "https://contoh.mazafathi.com",
    "source": "https://github.com/ferys2195/<repo>"
  },
  "is_pin": false,
  "sort_order": 18
}
```

## Template EN

```json
{
  "id": 18,
  "name": "Project Name",
  "projectType": "personal",
  "image": "https://ik.imagekit.io/mafhi/portfolio/<slug>.png",
  "category": "GIS & Mapping",
  "organization": "",
  "period": "2026",
  "description": "Professional 1-2 sentence description: the problem solved and the value of the application.",
  "highlights": [
    "Main technical feature or functional impact 1",
    "Main technical feature or functional impact 2",
    "Main technical feature or functional impact 3"
  ],
  "tech": [
    "Next.js 16",
    "React 19",
    "TypeScript"
  ],
  "links": {
    "demo": "https://contoh.mazafathi.com",
    "source": "https://github.com/ferys2195/<repo>"
  },
  "is_pin": false,
  "sort_order": 18
}
```

## Aturan field

| Field | Aturan |
| --- | --- |
| `id` | Integer unik, `max(id) + 1`. Untuk beberapa entri, urutkan penambahan. Jangan memakai ulang ID yang sudah dihapus. |
| `name` | Nama produk yang bersih; boleh sama di ID/EN bila itu nama merek. |
| `projectType` | `personal` atau `client`. |
| `image` | `https://ik.imagekit.io/mafhi/portfolio/<slug>.png`. Jangan mengarang aset; tandai bila gambar belum diunggah. |
| `category` | Pasangan ID/EN yang valid (tabel di bawah). |
| `organization` | Nama institusi/klien untuk `client`; **kosong** untuk `personal`. |
| `period` | `"2026"` atau rentang seperti `"Sep 2025 - Nov 2025"`. |
| `description` | 1-2 kalimat padat, fokus nilai dan masalah yang diselesaikan. Bukan copy-paste README. |
| `highlights` | 3-4 poin fitur teknis/dampak. Bukan daftar tech dan bukan kalimat pemasaran kosong. |
| `tech` | Array string dari manifest/README, sertakan versi mayor bila diketahui. |
| `links` | Object; key yang diizinkan hanya `demo` dan `source`. |
| `links.demo` | Hanya URL publik yang aktif. |
| `links.source` | Hanya jika repo **publik**. Repo privat tidak boleh punya `source`. |
| `is_pin` | `true` hanya untuk project unggulan. Usulan, bukan keputusan final. |
| `sort_order` | Integer prioritas tampilan. Usulan: `max(sort_order) + 1` untuk entri baru, atau sesuaikan bila ingin dipin. |

## Pasangan kategori

| ID | EN |
| --- | --- |
| Pemerintahan | Government |
| GIS & Pemetaan | GIS & Mapping |
| Keuangan | Finance |
| Pendidikan | Education |
| Website Korporat | Corporate Website |
| Pembelajaran Bahasa | Language Learning |
| Karir | Career |
| Permainan | Game |
| Portfolio | Portfolio |

## Aturan bilingual

- `id`, `projectType`, `image`, `period`, `tech`, `links`, `is_pin`, dan
  `sort_order` **identik** di kedua bahasa.
- `category` harus pasangan yang benar, bukan terjemahan bebas.
- `description` dan `highlights` diterjemahkan, bukan disalin mentah.
- Nama organisasi/klien dipertahankan; boleh ditambah konteks bahasa bila perlu.
- Jangan menerjemahkan nama merek/produk.

## Repo privat

Jika repo privat:

- **hapus** `links.source`;
- sertakan `links.demo` hanya jika ada URL publik;
- deskripsi tidak boleh membocorkan detail internal klien;
- gunakan nama organisasi yang sudah dipublikasikan di portfolio.

## Prosedur penulisan

1. Tentukan semua ID baru lebih dulu (`max(id) + 1`, `+2`, dst.).
2. Tambahkan entri ke `lang/id/projects.json`.
3. Tambahkan entri ke `lang/en/projects.json` pada posisi array yang sama.
4. Salin `lang/en/projects.json` ke `projects.json` (root harus identik).
5. Perbarui `references/repo-map.json` dan `lastAudit`.
6. Jalankan:
   ```bash
   python .opencode/skills/portfolio-repo-audit/scripts/audit_repos.py validate
   ```
7. Jika ada error, perbaiki sebelum commit. Warning pada entri lama boleh
   dilaporkan terpisah.

## Checklist kualitas

- [ ] Deskripsi menjelaskan nilai, bukan hanya daftar teknologi.
- [ ] 3-4 highlight, masing-masing unik dan konkret.
- [ ] Tech stack sesuai manifest, bukan tebakan.
- [ ] Kategori ID/EN berpasangan.
- [ ] `organization` konsisten dengan `projectType`.
- [ ] `links.source` hanya untuk repo publik.
- [ ] `links.demo` aktif dan bukan URL lokal.
- [ ] ID unik dan urutan array ID/EN sama.
- [ ] Root `projects.json` identik dengan `lang/en/projects.json`.
