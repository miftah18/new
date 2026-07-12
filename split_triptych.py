"""
split_triptych.py

Memecah file triptych (gambar ATAU video hasil generate Gemini/Veo) menjadi
3 bagian terpisah: left, center, right — masing-masing 1/3 lebar frame.

Support:
  - Gambar: .png .jpg .jpeg .webp .bmp
  - Video : .mp4 .mov .webm .mkv .avi

Requirement:
  - ffmpeg & ffprobe harus ada di PATH -> https://ffmpeg.org/download.html
  - Windows: download ffmpeg build, extract, tambahkan folder "bin"-nya ke PATH,
    atau taruh ffmpeg.exe & ffprobe.exe satu folder dengan script ini.

Cara pakai (single file):
    python split_triptych.py scene_1.png
    python split_triptych.py scene_1.mp4 --outdir output/scene_1 --prefix scene_1
    python split_triptych.py scene_1.png --gap 4        # kalau ada garis pemisah antar panel
    python split_triptych.py scene_1.mp4 --quality 20    # CRF video / q:v JPEG (kecil = lebih bagus)

Cara pakai (batch, semua file gambar/video dalam satu folder):
    python split_triptych.py raw_scenes/ --batch --outdir output/panels

Dipakai dari kode lain (mis. dipanggil setelah Playwright selesai capture triptych):
    from split_triptych import split_file
    from pathlib import Path

    panels = split_file(Path("raw_scenes/scene_1.png"), Path("output/scene_1"), "scene_1", gap=0, quality=18)
    # panels -> [Path(".../scene_1_left.png"), Path(".../scene_1_center.png"), Path(".../scene_1_right.png")]
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi"}
PANEL_NAMES = ["left", "center", "right"]


class FFmpegNotFoundError(Exception):
    pass


def check_ffmpeg_available():
    for tool in ("ffmpeg", "ffprobe"):
        try:
            subprocess.run([tool, "-version"], capture_output=True, check=True)
        except (FileNotFoundError, subprocess.CalledProcessError) as e:
            raise FFmpegNotFoundError(
                f"'{tool}' tidak ditemukan di PATH. Install ffmpeg dulu: "
                "https://ffmpeg.org/download.html (Windows: extract lalu tambahkan folder bin ke PATH)."
            ) from e


def probe_dimensions(path: Path) -> tuple[int, int]:
    """Ambil width, height dari file gambar/video pakai ffprobe."""
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "json",
        str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    if not streams:
        raise ValueError(f"Tidak bisa membaca dimensi dari {path} (bukan file gambar/video valid?)")
    return int(streams[0]["width"]), int(streams[0]["height"])


def build_crop_filter(width: int, gap: int, panel_index: int) -> str:
    """
    Filter crop ffmpeg untuk 1 dari 3 panel (0=left, 1=center, 2=right).
    gap = lebar celah/border antar panel dalam px (0 kalau triptych menyatu tanpa garis).
    """
    panel_width = (width - gap * 2) // 3
    x_offset = panel_index * (panel_width + gap)
    return f"crop={panel_width}:ih:{x_offset}:0"


def split_file(input_path: Path, outdir: Path, prefix: str, gap: int = 0, quality: int = 18) -> list[Path]:
    """Pecah satu file triptych jadi 3 file panel. Return list path hasil (left, center, right)."""
    if not input_path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {input_path}")

    ext = input_path.suffix.lower()
    is_image = ext in IMAGE_EXTS
    is_video = ext in VIDEO_EXTS

    if not (is_image or is_video):
        raise ValueError(
            f"Ekstensi '{ext}' tidak dikenali. Dukung gambar {sorted(IMAGE_EXTS)} "
            f"atau video {sorted(VIDEO_EXTS)}"
        )

    width, height = probe_dimensions(input_path)
    print(f"[info] {input_path.name}: {width}x{height} ({'video' if is_video else 'gambar'})")

    outdir.mkdir(parents=True, exist_ok=True)
    output_paths = []

    for i, name in enumerate(PANEL_NAMES):
        crop_filter = build_crop_filter(width, gap, i)
        out_path = outdir / f"{prefix}_{name}{ext}"

        cmd = ["ffmpeg", "-y", "-i", str(input_path), "-vf", crop_filter]

        if is_image:
            if ext in (".jpg", ".jpeg"):
                cmd += ["-q:v", str(quality)]
            cmd += [str(out_path)]
        else:
            # video: re-encode video stream, audio (kalau ada) di-copy langsung tanpa re-encode
            cmd += [
                "-c:v", "libx264",
                "-crf", str(quality),
                "-preset", "medium",
                "-c:a", "copy",
                str(out_path),
            ]

        print(f"[run] {name}: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg gagal untuk panel '{name}':\n{result.stderr[-1500:]}")
        output_paths.append(out_path)

    print(f"[done] {input_path.name} -> 3 panel dibuat di {outdir}")
    for p in output_paths:
        print(f"  - {p.name}")

    return output_paths


def split_batch(input_dir: Path, outdir: Path, gap: int = 0, quality: int = 18) -> dict[str, list[Path]]:
    """Proses semua gambar/video dalam satu folder. Nama file (tanpa ekstensi) dipakai sebagai prefix."""
    if not input_dir.is_dir():
        raise NotADirectoryError(f"{input_dir} bukan folder")

    all_exts = IMAGE_EXTS | VIDEO_EXTS
    files = sorted(p for p in input_dir.iterdir() if p.suffix.lower() in all_exts)

    if not files:
        print(f"[warn] Tidak ada file gambar/video yang dikenali di {input_dir}")
        return {}

    results = {}
    for f in files:
        try:
            results[f.name] = split_file(f, outdir, f.stem, gap=gap, quality=quality)
        except Exception as e:
            print(f"[error] Gagal memproses {f.name}: {e}")

    print(f"\n[summary] {len(results)}/{len(files)} file berhasil dipecah -> {outdir}")
    return results


def main():
    parser = argparse.ArgumentParser(
        description="Pecah triptych (gambar/video) jadi 3 panel: left, center, right, pakai ffmpeg."
    )
    parser.add_argument("input", type=str, help="Path file triptych, atau folder kalau pakai --batch")
    parser.add_argument("--batch", action="store_true", help="Proses semua file dalam folder 'input'")
    parser.add_argument("--outdir", type=str, default=None, help="Folder output (default: sama dengan folder input)")
    parser.add_argument("--prefix", type=str, default=None, help="Prefix nama file output (mode single saja, default: nama file tanpa ekstensi)")
    parser.add_argument("--gap", type=int, default=0, help="Lebar celah/border antar panel dalam px kalau ada (default 0)")
    parser.add_argument("--quality", type=int, default=18, help="JPEG q:v (2-31) atau video CRF (0-51), kecil = lebih bagus. Default 18.")
    args = parser.parse_args()

    try:
        check_ffmpeg_available()
    except FFmpegNotFoundError as e:
        print(f"[fatal] {e}")
        sys.exit(1)

    input_path = Path(args.input)

    try:
        if args.batch:
            outdir = Path(args.outdir) if args.outdir else input_path / "panels"
            split_batch(input_path, outdir, gap=args.gap, quality=args.quality)
        else:
            outdir = Path(args.outdir) if args.outdir else input_path.parent
            prefix = args.prefix if args.prefix else input_path.stem
            split_file(input_path, outdir, prefix, gap=args.gap, quality=args.quality)
    except Exception as e:
        print(f"[fatal] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
