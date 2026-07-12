from __future__ import annotations

import argparse
from pathlib import Path

from core.pipeline import GeminiPipeline
from core.config import DEFAULT_SETTINGS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Jalankan pipeline gambar/video Gemini secara dinamis")
    parser.add_argument("--mode", choices=["image", "video"], default="image")
    parser.add_argument("--account", default="akun1")
    parser.add_argument("--scene", default="scene_1")
    parser.add_argument("--panel", default="center")
    parser.add_argument("--output", type=str, default=None)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    pipeline = GeminiPipeline(settings=DEFAULT_SETTINGS)

    if args.mode == "image":
        output_path = Path(args.output) if args.output else build_output_path(
            pipeline.settings.output_dir,
            args.account,
            args.scene,
            "images",
            "triptych.png",
        )
        pipeline.run_image_generation(args.account, args.scene, output_path)
    else:
        output_path = Path(args.output) if args.output else build_output_path(
            pipeline.settings.videos_dir,
            args.account,
            args.scene,
            "panels",
            f"{args.panel}.mp4",
        )
        pipeline.run_video_generation(args.account, args.scene, args.panel, output_path)


if __name__ == "__main__":
    main()
