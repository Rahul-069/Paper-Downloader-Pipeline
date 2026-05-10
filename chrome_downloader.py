import undetected_chromedriver as uc
from bs4 import BeautifulSoup
import time
import os
import re
from seleniumbase import SB
import random
import pyautogui
import pyperclip
from seleniumbase import SB
from bs4 import BeautifulSoup
import random, time, os
import selenium.webdriver.remote.webdriver as _rwd

DOWNLOAD_FOLDER = os.path.abspath("api_downloaded_papers")
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)


def sanitize_filename(name: str, max_length: int = 100) -> str:
    name = re.sub(r'[\\/*?:"<>|]', "", name)
    name = re.sub(r'\s+', "_", name.strip())
    return name[:max_length]


# ─────────────────────────────────────────────────────────────────────────────
# ✅ NEW: Robust download detector
# ─────────────────────────────────────────────────────────────────────────────
def wait_for_download(before_files, timeout=60):
    elapsed = 0

    while elapsed < timeout:
        current_files = set(os.listdir(DOWNLOAD_FOLDER))
        new_files = current_files - before_files

        pdf_files = [f for f in new_files if f.endswith(".pdf")]
        cr_files  = [f for f in new_files if f.endswith(".crdownload")]

        # ✅ If PDF appears → done
        if pdf_files:
            return os.path.join(DOWNLOAD_FOLDER, pdf_files[0])

        # ⏳ Still downloading
        time.sleep(2)
        elapsed += 2
        print(f"      ⏳ {elapsed}s...")

    return None


def download_sciencedirect(url: str, title: str = "") -> bool:
    print(f"\n   [ScienceDirect Browser Downloader]")
    print(f"   🌐 URL: {url}")

    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option("prefs", {
        "download.default_directory": DOWNLOAD_FOLDER,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,
        "safebrowsing.enabled": True,
    })

    driver = uc.Chrome(options=options, version_main=147)

    try:
        driver.get(url)
        print(f"   ⏳ Waiting for Cloudflare to pass...")
        time.sleep(10)
        print(f"   ✅ Page loaded: {driver.title}")

        # ── Find ViewPDF link ─────────────────────────────────────────────
        soup = BeautifulSoup(driver.page_source, "html.parser")
        pdf_url = None

        for tag in soup.find_all("a", href=True):
            text = tag.get_text(strip=True).lower()
            href = tag["href"]
            if text == "viewpdf" and ("pdfft" in href or "pid" in href):
                pdf_url = "https://www.sciencedirect.com" + href
                break

        if not pdf_url:
            print(f"   ❌ ViewPDF link not found on page.")
            return False

        print(f"   📄 PDF URL: {pdf_url}")

        # ✅ Track files BEFORE download
        before_files = set(os.listdir(DOWNLOAD_FOLDER))

        # ── Trigger download ──────────────────────────────────────────────
        driver.get(pdf_url)
        time.sleep(3)

        print(f"   ⏳ Waiting for download...")

        downloaded_file = wait_for_download(before_files)

        if not downloaded_file:
            print(f"   ❌ Download timed out.")
            return False

        # ── Rename ────────────────────────────────────────────────────────
        final_path = os.path.join(
            DOWNLOAD_FOLDER,
            sanitize_filename(title or "sciencedirect_paper") + ".pdf"
        )

        if downloaded_file != final_path:
            os.rename(downloaded_file, final_path)

        size_kb = os.path.getsize(final_path) / 1024
        print(f"   ✅ Saved ({size_kb:.1f} KB): {final_path}")
        return True

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    finally:
        driver.quit()


def download_springer(url: str, title: str = "") -> bool:
    print(f"\n   [Springer Browser Downloader]")
    print(f"   🌐 URL: {url}")

    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option("prefs", {
        "download.default_directory": DOWNLOAD_FOLDER,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,
        "safebrowsing.enabled": True,
    })

    driver = uc.Chrome(options=options, version_main=147)

    try:
        driver.get(url)
        print(f"   ⏳ Waiting for page to load...")
        time.sleep(8)
        print(f"   ✅ Page loaded: {driver.title}")

        soup = BeautifulSoup(driver.page_source, "html.parser")
        pdf_url = None

        for tag in soup.find_all("a", href=True):
            href = tag["href"]
            text = tag.get_text(strip=True).lower()

            if any([
                "/content/pdf/" in href,
                href.endswith(".pdf"),
                "download=true" in href and ".pdf" in href,
                "pdf" in text and ("download" in text or "full" in text),
            ]):
                if href.startswith("/"):
                    pdf_url = "https://link.springer.com" + href
                elif href.startswith("http"):
                    pdf_url = href
                break

        if not pdf_url:
            print(f"   ❌ PDF link not found on page.")
            return False

        print(f"   📄 PDF URL: {pdf_url}")

        # ✅ Track files BEFORE download
        before_files = set(os.listdir(DOWNLOAD_FOLDER))

        driver.get(pdf_url)
        time.sleep(3)

        print(f"   ⏳ Waiting for download...")

        downloaded_file = wait_for_download(before_files)

        if not downloaded_file:
            print(f"   ❌ Download timed out.")
            return False

        final_path = os.path.join(
            DOWNLOAD_FOLDER,
            sanitize_filename(title or "springer_paper") + ".pdf"
        )

        if downloaded_file != final_path:
            os.rename(downloaded_file, final_path)

        size_kb = os.path.getsize(final_path) / 1024
        print(f"   ✅ Saved ({size_kb:.1f} KB): {final_path}")
        return True

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    finally:
        driver.quit()

def download_wiley(url: str, title: str = "") -> bool:
    """
    Download a PDF from Wiley using undetected Chrome.
    Constructs the PDF URL from the DOI in the article URL,
    then triggers auto-download.
    """
    print(f"\n   [Wiley Browser Downloader]")
    print(f"   🌐 URL: {url}")

    # ── Build PDF URL from article URL ────────────────────────────────
    # Article URL: /doi/10.1111/gcb.16789  or  /doi/abs/10.1111/gcb.16789
    # PDF URL:     /doi/pdf/10.1111/gcb.16789
    pdf_url = re.sub(
        r'/doi/(abs/|full/|epdf/)?',
        '/doi/pdf/',
        url.split("?")[0]   # strip query params
    )
    print(f"   📄 PDF URL: {pdf_url}")

    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option("prefs", {
        "download.default_directory"        : DOWNLOAD_FOLDER,
        "download.prompt_for_download"      : False,
        "download.directory_upgrade"        : True,
        "plugins.always_open_pdf_externally": True,
        "safebrowsing.enabled"              : True,
    })

    driver = uc.Chrome(options=options, version_main=146)

    try:
        # Step 1: Visit article landing page first (get cookies/session)
        print(f"   ⏳ Visiting landing page…")
        driver.get(url)
        time.sleep(6)
        print(f"   ✅ Page loaded: {driver.title}")

        # Step 2: Take snapshot before download
        before_download = set(
            f for f in os.listdir(DOWNLOAD_FOLDER) if f.endswith(".pdf")
        )

        # Step 3: Navigate to PDF URL
        driver.get(pdf_url)
        time.sleep(3)

        # Step 4: Wait for download
        print(f"   ⏳ Waiting for download…")
        timeout, elapsed, downloaded_file = 60, 0, None

        while elapsed < timeout:
            current_files = set(os.listdir(DOWNLOAD_FOLDER))
            new_pdfs      = [f for f in current_files
                             if f.endswith(".pdf") and f not in before_download]
            crdownloads   = [f for f in current_files if f.endswith(".crdownload")]

            if new_pdfs and not crdownloads:
                downloaded_file = os.path.join(DOWNLOAD_FOLDER, new_pdfs[-1])
                break

            time.sleep(2)
            elapsed += 2
            print(f"      ⏳ {elapsed}s…")

        if not downloaded_file:
            print(f"   ❌ Download timed out.")
            return False

        # Step 5: Rename to title
        final_path = os.path.join(
            DOWNLOAD_FOLDER,
            sanitize_filename(title or "wiley_paper") + ".pdf"
        )
        if downloaded_file != final_path:
            os.rename(downloaded_file, final_path)

        size_kb = os.path.getsize(final_path) / 1024
        print(f"   ✅ Saved ({size_kb:.1f} KB): {final_path}")
        return True

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    finally:
        driver.quit()


def download_researchgate(url: str) -> bool:
    print(f"\n   [ResearchGate Downloader]")
    print(f"   🌐 URL: {url}")

    try:
        with SB(
            uc=True,
            locale="en",
            window_size="1920,1080",
        ) as sb:

            # ── Step 1: Load publication page ─────────────────────────────────
            print(f"   ⏳ Opening page with Cloudflare bypass...")
            sb.uc_open_with_reconnect(url, reconnect_time=10)  # increased from 6
            sb.sleep(random.uniform(2, 4))

            # ── Step 2: Handle CAPTCHA ────────────────────────────────────────
            try:
                print(f"   ⏳ Checking for CAPTCHA...")

                captcha_appeared = False
                for _ in range(5):  # 5 x 2s = 10s max (reduced from 30s)
                    page = sb.get_page_source()
                    if any(keyword in page.lower() for keyword in [
                        "cf-turnstile",
                        "challenge-form",
                        "turnstile",
                        "cf_challenge",
                    ]):
                        captcha_appeared = True
                        print(f"   🔲 CAPTCHA detected — waiting for checkbox to render...")
                        sb.sleep(3)
                        break
                    sb.sleep(2)

                if captcha_appeared:
                    sb.uc_gui_click_captcha()
                    sb.sleep(3)
                    print(f"   ✅ CAPTCHA clicked")
                else:
                    print(f"   ℹ️  No CAPTCHA — proceeding...")

            except Exception as e:
                print(f"   ⚠️  CAPTCHA handling skipped: {e}")

            print(f"   ✅ Page loaded: {sb.get_page_title()}")

            # ── Step 3: Human scrolling ───────────────────────────────────────
            sb.execute_script("window.scrollTo(0, 400);")
            sb.sleep(random.uniform(1, 2))
            sb.execute_script("window.scrollTo(0, 0);")
            sb.sleep(random.uniform(0.5, 1))

            # ── Step 4: Derive filename from page title ───────────────────────
            raw_title = sb.driver.title
            if raw_title.lower().startswith("(pdf)"):
                raw_title = raw_title[5:].strip()
            if not raw_title:
                raw_title = "researchgate_paper"

            save_path = os.path.join(
                DOWNLOAD_FOLDER,
                sanitize_filename(raw_title) + ".pdf"
            )
            print(f"   📝 Will save as: {os.path.basename(save_path)}")

            # ── Step 5: Skip if already downloaded ───────────────────────────
            if os.path.exists(save_path) and os.path.getsize(save_path) > 5000:
                print(f"   ⏭️  Already exists, skipping.")
                return True

            # ── Step 6: Find PDF URL ──────────────────────────────────────────
            soup    = BeautifulSoup(sb.get_page_source(), "html.parser")
            pdf_url = None

            for tag in soup.find_all("a", href=True):
                text = tag.get_text(strip=True).lower()
                href = tag["href"]
                if any(p in text for p in [
                    "download full-text pdf", "download pdf", "full-text pdf"
                ]) and href.startswith("http"):
                    pdf_url = href
                    break

            if not pdf_url:
                for tag in soup.find_all("a", href=True):
                    href = tag["href"]
                    if "researchgate.net" in href and ".pdf" in href.lower():
                        pdf_url = href
                        break

            if not pdf_url:
                print(f"   ❌ PDF link not found.")
                return False

            print(f"   📄 PDF URL: {pdf_url}")

            # ── Step 7: Navigate to PDF URL (raw driver, bypasses SB patch) ───
            print(f"   ⬇️  Opening PDF in Chrome viewer...")
            import selenium.webdriver.remote.webdriver as _rwd
            _rwd.WebDriver.get(sb.driver, pdf_url)
            sb.sleep(4)

            # ── Step 8: Snapshot before download ─────────────────────────────
            before = set(
                f for f in os.listdir(DOWNLOAD_FOLDER)
                if f.endswith(".pdf") or f.endswith(".crdownload")
            )

            # ── Step 9: Ctrl+S to trigger save dialog ────────────────────────
            print(f"   ⌨️  Sending Ctrl+S to trigger download...")
            pyautogui.hotkey("ctrl", "s")
            sb.sleep(2)

            pyautogui.hotkey("ctrl", "a")
            sb.sleep(0.3)
            pyperclip.copy(save_path)
            pyautogui.hotkey("ctrl", "v")
            sb.sleep(0.3)
            pyautogui.press("enter")
            sb.sleep(3)

            # ── Step 10: Wait for download ────────────────────────────────────
            print(f"   ⏳ Waiting for download...")
            timeout, elapsed = 60, 0

            while elapsed < timeout:
                if os.path.exists(save_path) and os.path.getsize(save_path) > 5000:
                    break

                current  = set(os.listdir(DOWNLOAD_FOLDER))
                new_pdfs = [
                    f for f in current
                    if f.endswith(".pdf") and f not in before
                ]
                partial  = [f for f in current if f.endswith(".crdownload")]

                if new_pdfs and not partial:
                    downloaded = os.path.join(DOWNLOAD_FOLDER, new_pdfs[-1])
                    if downloaded != save_path:
                        if os.path.exists(save_path):
                            os.remove(save_path)
                        os.rename(downloaded, save_path)
                    break

                time.sleep(2)
                elapsed += 2
                print(f"      ⏳ {elapsed}s...")

            # ── Step 11: Verify ───────────────────────────────────────────────
            if not os.path.exists(save_path) or os.path.getsize(save_path) < 5000:
                print(f"   ❌ Download failed or file too small.")
                return False

            size_kb = os.path.getsize(save_path) / 1024
            print(f"   ✅ Saved ({size_kb:.1f} KB): {os.path.basename(save_path)}")
            return True

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False



# ── Standalone test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    # download_researchgate(url="https://www.researchgate.net/publication/403963262_From_Dopamine_to_Devotion_Is_Love_Controllable")
    download_researchgate(url="https://www.researchgate.net/publication/343634991_The_cork_oak_in_the_Mountains_of_Palermo_Italy_ecological_insights_from_the_south-eastern_edge_of_its_distribution_range")
    # download_sciencedirect(
    #     url="https://www.sciencedirect.com/science/article/pii/S0308521X25000939",
    #     # url = "",
    #     title="test_paper"
    # )
