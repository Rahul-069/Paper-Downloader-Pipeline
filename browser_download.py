# browser_download.py

import undetected_chromedriver as uc
import os
import time
import re

DOWNLOAD_FOLDER = os.path.abspath("api_downloaded_papers")
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)


def sanitize_filename(name: str, max_length: int = 100) -> str:
    name = re.sub(r'[\\/*?:"<>|]', "", name)
    name = re.sub(r'\s+', "_", name.strip())
    return name[:max_length]


def wait_for_download(folder: str, timeout: int = 60) -> str | None:
    """Wait until a completed PDF appears in the download folder."""
    before = set(os.listdir(folder))
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(1)
        after = set(os.listdir(folder))
        new_files = after - before
        completed = [f for f in new_files
                     if f.endswith(".pdf") and not f.endswith(".crdownload")]
        if completed:
            return os.path.join(folder, completed.pop())
    return None


def browser_download(pdf_url: str, title: str) -> bool:
    """
    Open pdf_url in undetected Chrome and wait for auto-download.
    Chrome is configured to auto-save PDFs instead of opening them.
    """
    print(f"\n   [Browser Fallback]")
    print(f"   🌐 Opening: {pdf_url}")

    options = uc.ChromeOptions()
    options.add_experimental_option("prefs", {
        "download.default_directory"        : DOWNLOAD_FOLDER,
        "download.prompt_for_download"      : False,
        "download.directory_upgrade"        : True,
        "plugins.always_open_pdf_externally": True,  # auto-download instead of viewing
        "safebrowsing.enabled"              : True,
    })

    driver = uc.Chrome(options=options, version_main=147)
    driver.maximize_window()

    try:
        driver.get(pdf_url)
        print(f"   ⏳ Waiting for download to complete…")

        downloaded = wait_for_download(DOWNLOAD_FOLDER, timeout=60)
        if downloaded:
            final_path = os.path.join(
                DOWNLOAD_FOLDER,
                sanitize_filename(title or "paper") + ".pdf"
            )
            if downloaded != final_path:
                os.rename(downloaded, final_path)
            size_kb = os.path.getsize(final_path) / 1024
            print(f"   ✅ Saved ({size_kb:.0f} KB): {final_path}")
            return True

        print(f"   ❌ Download timed out — no PDF appeared.")
        return False

    except Exception as e:
        print(f"   ❌ Browser error: {e}")
        return False
    finally:
        driver.quit()