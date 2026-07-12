"""
generate_video.py

Otomasi tahap image-to-video pakai Gemini Veo 3, dijalankan SETELAH gambar
per-panel sudah di-generate & di-crop (hasil dari multibrowser.py + prompt_builder.py).

CATATAN PENTING (per dokumentasi resmi Gemini App, dicek Juli 2026):
- Tombolnya BEDA dari mode gambar: bukan "Upload & alat" -> "Buat gambar",
  tapi tombol "Alat Buat video" di bawah kotak teks.
- Untuk generate dari foto: klik "Tambahkan gambar", upload file gambarnya.
- Durasi video di aplikasi Gemini TETAP 8 detik, tidak bisa diatur dari prompt/UI.
- Butuh akun Google AI Pro/Ultra, dan ada kuota bulanan (dapat notifikasi kalau mendekati limit).
- Proses generate video makan waktu 1-2 menit (lebih lama dari gambar).
- Download hasil video lewat tombol "Bagikan" -> "Simpan ke perangkat", BUKAN
  trik canvas seperti di generate_image (karena ini video, bukan <img>).

PENTING: Selector di bawah ini (nama tombol, dsb) mengikuti teks yang tercantum
di dokumentasi resmi Gemini App per Juli 2026. Karena UI Google bisa berubah
sewaktu-waktu dan bisa berbeda sedikit per akun/rollout, JALANKAN DULU DENGAN
headless=False dan perhatikan apakah tiap langkah berhasil sebelum dipakai batch.
Kalau ada selector yang meleset, cek nama tombol aktual di browser (klik kanan
-> Inspect) dan sesuaikan get_by_role(...)-nya.
"""

from core.pipeline import GeminiPipeline


def main() -> None:
    pipeline = GeminiPipeline()
    pipeline.run_video_generation("akun1", "scene_1", "center", pipeline.root_dir / "videos" / "scene_1_center.mp4")


if __name__ == "__main__":
    main()