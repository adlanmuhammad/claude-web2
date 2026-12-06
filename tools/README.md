# Generator

Skrip yang menghasilkan `index.html`. Disimpan supaya halaman bisa di-build ulang.

| File | Fungsi |
|---|---|
| `template.html` | Kerangka halaman: CSS, markup, dan JavaScript (orchestrator suasana, WebGL, hover/pop-up) |
| `assemble.py` | Menggabungkan template dengan semua vektor (pemandangan, bulan, burung, bintang, meja) menjadi `index.html` |
| `tone_svg.py` | Menyelaraskan warna aset meja dengan warna tembok (`DC_VAR=1` → token `color-mix` untuk CSS) |
| `vec_style.py`, `extras.py`, `plant.py` | Gaya flat, tanaman pot, keyboard, mouse, gantungan kunci, cahaya layar |
| `build_desk.py` | Mengubah SVG meja menjadi SVG inline + kelas warna + mask cahaya |
| `src/` | Aset sumber: ilustrasi meja asli dan gantungan kunci |

Catatan: data hasil tracing pemandangan (label region, bentuk vektor, objek langit) belum disertakan. Untuk perubahan kecil, edit `index.html` secara langsung.
