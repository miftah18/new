from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Sequence

from playwright.sync_api import Locator, Page


def wait_for_locator(page: Page, selectors: Sequence[object], timeout_ms: int = 30000) -> Locator:
    deadline = time.time() + (timeout_ms / 1000)
    last_error: Exception | None = None
    while time.time() < deadline:
        for selector in selectors:
            try:
                if isinstance(selector, tuple):
                    role, name_pattern = selector
                    locator = page.get_by_role(role, name=name_pattern)
                else:
                    locator = page.locator(str(selector))
                if locator.count() > 0:
                    return locator.first
            except Exception as exc:  # noqa: BLE001
                last_error = exc
        page.wait_for_timeout(1000)
    raise TimeoutError(f"Locator not found: {selectors} ({last_error})")


def click_any(page: Page, selectors: Sequence[object], timeout_ms: int = 30000) -> Locator:
    deadline = time.time() + (timeout_ms / 1000)
    last_error: Exception | None = None
    while time.time() < deadline:
        for selector in selectors:
            try:
                locator = wait_for_locator(page, [selector], timeout_ms=5000)
                locator.scroll_into_view_if_needed()
                locator.click(timeout=5000)
                return locator
            except Exception as exc:  # noqa: BLE001
                last_error = exc
        page.wait_for_timeout(1000)
    raise TimeoutError(f"Unable to click: {selectors} ({last_error})")


def save_image_from_element(page: Page, output_path: str | Path, timeout_ms: int = 180000) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    deadline = time.time() + (timeout_ms / 1000)
    last_error: Exception | None = None

    while time.time() < deadline:
        try:
            all_images = page.locator("img").all()
            for img in all_images:
                try:
                    box = img.bounding_box()
                except Exception as exc:  # noqa: BLE001
                    last_error = exc
                    continue
                if box and box["width"] > 100:
                    data_url = img.evaluate("""
                        (img) => {
                            const canvas = document.createElement('canvas');
                            canvas.width = img.naturalWidth;
                            canvas.height = img.naturalHeight;
                            const ctx = canvas.getContext('2d');
                            ctx.drawImage(img, 0, 0);
                            return canvas.toDataURL('image/png');
                        }
                    """)
                    _, encoded = data_url.split(",", 1)
                    output_path.write_bytes(__import__("base64").b64decode(encoded))
                    return
            last_error = RuntimeError("Gambar hasil generate belum muncul")
        except Exception as exc:  # noqa: BLE001
            last_error = exc
        page.wait_for_timeout(5000)

    raise RuntimeError(f"Gambar hasil generate tidak ditemukan setelah menunggu: {last_error}")


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
