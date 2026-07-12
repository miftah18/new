from __future__ import annotations

from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from core.browser import get_browser_context
from core.config import DEFAULT_SETTINGS, build_output_path, ensure_dir
from core.logging.setup import configure_logging
from core.prompts import build_prompt_from_files, build_video_prompt
from core.utils import click_any, wait_for_locator


class GeminiPipeline:
    def __init__(self, settings=None, root_dir: Path | None = None, log_file: str | None = None) -> None:
        self.settings = settings or DEFAULT_SETTINGS
        self.root_dir = root_dir or self.settings.root_dir
        self.accounts = self.settings.accounts
        self.logger = configure_logging(log_file or str(self.settings.root_dir / "logs" / "gemini.log"))

    def build_image_prompt(self, scene: str = "scene_1") -> str:
        return build_prompt_from_files(
            str(self.settings.prompt_schema_path),
            str(self.settings.prompt_data_path),
            scene=scene,
        )

    def build_video_prompt(self, scene: str = "scene_1", panel: str = "center") -> str:
        data = self.load_video_data()
        return build_video_prompt(data, scene, panel)

    def load_video_data(self) -> dict[str, Any]:
        return self._load_json(self.settings.video_prompt_data_path)

    def _load_json(self, path: Path) -> dict[str, Any]:
        import json

        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def run_image_generation(self, account_key: str, scene: str, output_path: str | Path) -> None:
        output_path = Path(output_path)
        ensure_dir(output_path.parent)
        prompt_text = self.build_image_prompt(scene)
        self.logger.info("Mulai generate gambar untuk akun %s, scene %s", account_key, scene)
        with sync_playwright() as playwright:
            self._run_account(playwright, account_key, prompt_text, output_path)
        self.logger.info("Selesai generate gambar -> %s", output_path)

    def run_video_generation(self, account_key: str, scene: str, panel: str, output_path: str | Path) -> None:
        output_path = Path(output_path)
        ensure_dir(output_path.parent)
        image_path = self.settings.crops_dir / f"{scene}_{panel}.png"
        motion_prompt = self.build_video_prompt(scene, panel)
        self.logger.info("Mulai generate video untuk akun %s, scene %s, panel %s", account_key, scene, panel)
        with sync_playwright() as playwright:
            self._run_video_account(playwright, account_key, str(image_path), motion_prompt, str(output_path))
        self.logger.info("Selesai generate video -> %s", output_path)

    def _run_account(self, playwright, account_key: str, prompt_text: str, output_path: Path) -> None:
        context, is_new = get_browser_context(playwright, account_key)
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://gemini.google.com/app", wait_until="domcontentloaded")
        self._wait_for_gemini_ready(page, account_key, is_new)
        self._generate_image(page, prompt_text, output_path)

    def _run_video_account(self, playwright, account_key: str, image_path: str, motion_prompt: str, output_path: str) -> None:
        context, is_new = get_browser_context(playwright, account_key)
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://gemini.google.com/app", wait_until="domcontentloaded")
        self._wait_for_gemini_ready(page, account_key, is_new)
        self._generate_video(page, image_path, motion_prompt, output_path)

    def _wait_for_gemini_ready(self, page, account_key: str, is_new: bool) -> None:
        page.wait_for_timeout(3000)
        ui_selectors = [
            "text=Gemini",
            "textarea",
            "[contenteditable='true']",
            "button:has-text('Kirim pesan')",
            "button:has-text('Upload & alat')",
            "button:has-text('Alat Buat video')",
            "button:has-text('Buat gambar')",
        ]

        for _ in range(8):
            current_url = page.url.lower()
            if "accounts.google.com" in current_url or "signin" in current_url:
                print(f"[{account_key}] Halaman login terdeteksi. Menunggu sampai sesi siap...")
                page.wait_for_timeout(5000)
                continue

            for selector in ui_selectors:
                try:
                    if page.locator(selector).count() > 0:
                        return
                except Exception:
                    continue

            page.wait_for_timeout(3000)

        if "accounts.google.com" in page.url.lower() or "signin" in page.url.lower():
            print(f"[{account_key}] Login belum selesai. Menunggu interaksi manual jika diperlukan...")
            page.wait_for_timeout(10000)
            return

        if is_new:
            print(f"[{account_key}] Browser baru dibuka. Jika UI belum terlihat, proses akan tetap menunggu sebentar sebelum dilanjutkan.")

    def _generate_image(self, page, prompt_text: str, output_path: Path) -> None:
        from core.utils import save_image_from_element

        click_any(page, [("button", "Upload & alat")], timeout_ms=30000)
        click_any(page, [("menuitemcheckbox", "Buat gambar")], timeout_ms=30000)
        prompt_box = wait_for_locator(page, [("textbox", "Masukkan perintah untuk Gemini")], timeout_ms=30000)
        prompt_box.click()
        prompt_box.fill(prompt_text)
        click_any(page, [("button", "Kirim pesan")], timeout_ms=30000)
        try:
            page.wait_for_selector("text=/Membuat gambar Anda|Creating your image/", state="visible", timeout=10000)
            page.wait_for_selector("text=/Membuat gambar Anda|Creating your image/", state="hidden", timeout=90000)
        except Exception:
            page.wait_for_timeout(15000)
        save_image_from_element(page, output_path)

    def _generate_video(self, page, image_path: str, motion_prompt: str, output_path: str) -> None:
        import re
        import time

        click_any(page, [("button", re.compile(r"Alat Buat video|Create video|Buat video", re.I))], timeout_ms=30000)
        with page.expect_file_chooser() as fc_info:
            click_any(page, [("button", re.compile(r"Tambahkan gambar|Add image|Upload image", re.I))], timeout_ms=30000)
        fc_info.value.set_files(image_path)
        prompt_box = wait_for_locator(page, [("textbox", re.compile(r"Masukkan perintah untuk Gemini|Enter a prompt|Prompt", re.I))], timeout_ms=30000)
        prompt_box.click()
        prompt_box.fill(motion_prompt)
        click_any(page, [("button", re.compile(r"Kirim pesan|Send message|Send", re.I))], timeout_ms=30000)
        try:
            page.wait_for_selector("text=/Membuat video Anda|Creating your video|Generating video/", state="visible", timeout=15000)
            page.wait_for_selector("text=/Membuat video Anda|Creating your video|Generating video/", state="hidden", timeout=180000)
        except Exception:
            page.wait_for_timeout(15000)
        try:
            click_any(page, [("button", re.compile(r"Bagikan|Share|More options|Menu", re.I))], timeout_ms=30000)
            with page.expect_download(timeout=30000) as download_info:
                click_any(page, [("menuitem", re.compile(r"Simpan ke perangkat|Save to device|Download|Save", re.I))], timeout_ms=20000)
            download_info.value.save_as(output_path)
        except Exception as exc:
            raise RuntimeError(f"Gagal download video: {exc}") from exc
