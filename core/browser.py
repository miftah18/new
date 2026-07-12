from __future__ import annotations

import socket
from pathlib import Path
from typing import Any

from playwright.sync_api import BrowserContext, Playwright

from core.config import DEFAULT_SETTINGS


def is_port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex((host, port)) == 0


def get_browser_context(playwright: Playwright, account_key: str) -> tuple[BrowserContext, bool]:
    account = DEFAULT_SETTINGS.accounts[account_key]
    port = account.port
    user_data_dir = account.user_data_dir

    if is_port_open(port):
        print(f"[{account_key}] Browser sudah terbuka, connect ke port {port}...")
        browser = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
        context = browser.contexts[0]
        return context, False

    print(f"[{account_key}] Browser belum terbuka, membuka baru di port {port}...")
    context = playwright.chromium.launch_persistent_context(
        str(user_data_dir),
        headless=False,
        channel="chrome",
        args=[
            "--disable-blink-features=AutomationControlled",
            f"--remote-debugging-port={port}",
        ],
    )
    return context, True
