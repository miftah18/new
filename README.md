# Gemini Automation Pipeline

Proyek ini menyediakan pipeline sederhana untuk:
- merangkai prompt gambar triptych per scene,
- memecah hasil triptych menjadi 3 panel (kiri, tengah, kanan),
- menghasilkan prompt gerak untuk tiap panel pada tahap video,
- menjalankan otomatisasi browser melalui Playwright.

## Struktur Proyek

- `core/` : konfigurasi, utilitas, dan pipeline inti.
- `vidio/` : modul khusus untuk prompt dan workflow video.
- `tests/` : pengujian dan verifikasi awal.
- `run_pipeline.py` : entrypoint utama untuk menjalankan workflow.

## Instalasi

```bash
pip install -r requirements.txt
python -m playwright install
```

## Jalankan

```bash
python run_pipeline.py --mode image --account akun1 --scene scene_1 --output output/hasil_gambar.png
python run_pipeline.py --mode video --account akun1 --scene scene_1 --panel center --output output/scene_1_center.mp4
```

## Catatan

- Untuk memecah triptych, gunakan `split_triptych.py`.
- Untuk menambah scene baru, perbarui data pada `prompt_data.json` dan `prompt.txt` secara konsisten.
- Semua workflow utama diatur melalui modul di `core/` agar lebih bersih dan mudah diperluas.
