from core.pipeline import GeminiPipeline


def main() -> None:
    pipeline = GeminiPipeline()
    pipeline.run_image_generation("akun1", "scene_1", pipeline.root_dir / "output" / "hasil_gambar.png")


if __name__ == "__main__":
    main()