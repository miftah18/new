import socket
import base64
from playwright.sync_api import sync_playwright
from prompt_builder import build_prompt_from_files
from core.config import ACCOUNTS


def is_port_open(port, host="127.0.0.1"):
    """Cek apakah Chrome dengan debugging port ini sudah terbuka."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex((host, port)) == 0


def get_browser_context(playwright, account_key):
    """Kalau browser untuk akun ini sudah terbuka, connect saja. Kalau belum, buka baru.
    Return: (context, is_new_browser)
    """
    account = ACCOUNTS[account_key]
    port = account["port"]
    user_data_dir = account["user_data_dir"]

    if is_port_open(port):
        print(f"[{account_key}] Browser sudah terbuka, connect ke port {port}...")
        browser = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
        context = browser.contexts[0]
        return context, False
    else:
        print(f"[{account_key}] Browser belum terbuka, membuka baru di port {port}...")
        context = playwright.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            channel="chrome",
            args=[
                "--disable-blink-features=AutomationControlled",
                f"--remote-debugging-port={port}",
            ],
        )
        return context, True


def generate_image(page, prompt_text, output_path):
    """Logika ini SAMA PERSIS dengan versi yang sudah terbukti berhasil sebelumnya."""

    # Aktifkan mode "Buat gambar"
    page.get_by_role("button", name="Upload & alat").click()
    page.get_by_role("menuitemcheckbox", name="Buat gambar").click()

    # Isi & kirim prompt
    prompt_box = page.get_by_role("textbox", name="Masukkan perintah untuk Gemini")
    prompt_box.click()
    prompt_box.fill(prompt_text)
    page.get_by_role("button", name="Kirim pesan").click()

    # Tunggu loading selesai (cek 2 kemungkinan bahasa)
    try:
        page.wait_for_selector(
            'text=/Membuat gambar Anda|Creating your image/',
            state="visible", timeout=10000
        )
        print("Loading terdeteksi, menunggu selesai...")
        page.wait_for_selector(
            'text=/Membuat gambar Anda|Creating your image/',
            state="hidden", timeout=90000
        )
    except Exception:
        print("Loading text tidak terdeteksi tepat waktu, lanjut dengan jeda tambahan")

    print("Gambar selesai dibuat")
    page.wait_for_timeout(8000)

    # Cari elemen img dengan lebar > 100px (gambar hasil generate)
    all_images = page.locator('img').all()
    image_area = None
    for img in all_images:
        box = img.bounding_box()
        if box and box['width'] > 100:
            image_area = img

    if image_area is None:
        print("Gambar hasil generate tidak ditemukan.")
        return False

    # Ambil gambar asli (bukan screenshot) via canvas
    data_url = image_area.evaluate("""
        (img) => {
            const canvas = document.createElement('canvas');
            canvas.width = img.naturalWidth;
            canvas.height = img.naturalHeight;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(img, 0, 0);
            return canvas.toDataURL('image/png');
        }
    """)
    header, encoded = data_url.split(',', 1)
    with open(output_path, "wb") as f:
        f.write(base64.b64decode(encoded))

    print(f"Gambar asli berhasil disimpan sebagai {output_path}")
    return True


def run_for_account(playwright, account_key, prompt_text, output_path):
    context, is_new = get_browser_context(playwright, account_key)

    pages = context.pages
    page = pages[0] if pages else context.new_page()
    page.goto("https://gemini.google.com/app")
    page.wait_for_timeout(3000)

    # WAJIB: kalau browser baru dibuka, pastikan sudah login manual dulu sebelum lanjut.
    # Kalau browser sudah pernah dipakai (reuse), sesi login harusnya sudah tersimpan,
    # tapi kita tetap kasih kesempatan cek manual untuk jaga-jaga.
    if is_new:
        input(f"[{account_key}] Browser baru dibuka. Login manual dulu ke Gemini, "
              f"lalu tekan Enter di sini untuk lanjut...")
    else:
        print(f"[{account_key}] Reuse browser yang sudah ada, lanjut otomatis...")

    generate_image(page, prompt_text, output_path)


def main():
    prompt_scene1 = build_prompt_from_files(
        r"D:\project\gemini\prompt.txt",
        r"D:\project\gemini\prompt_data.json",
        scene="scene_1",
    )
    prompt_scene2 = build_prompt_from_files(
        r"D:\project\gemini\prompt.txt",
        r"D:\project\gemini\prompt_data.json",
        scene="scene_2",
    )

    with sync_playwright() as p:
        # akun1 -> browser sendiri, generate scene 1
        run_for_account(p, "akun1", prompt_scene1, "hasil_akun1_scene1.png")

        # akun2 -> browser sendiri (terpisah), generate scene 2
        run_for_account(p, "akun2", prompt_scene2, "hasil_akun2_scene2.png")

        print("Selesai. Browser dibiarkan terbuka untuk dipakai run berikutnya.")



if __name__ == "__main__":
    main()