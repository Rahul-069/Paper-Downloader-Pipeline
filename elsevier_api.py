import requests
import os
import re

DOWNLOAD_FOLDER = "api_downloaded_papers_new"
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

ELSEVIER_API_KEY = "6c050becc9cddccb318fb61b062363a4"   # ← paste your key here

def sanitize_filename(name: str, max_length: int = 100) -> str:
    name = re.sub(r'[\\/*?:"<>|]', "", name)
    name = re.sub(r'\s+', "_", name.strip())
    return name[:max_length]

def check_open_access(pii: str):
    """
    Check whether paper is Open Access using Elsevier metadata.
    """

    url = f"https://api.elsevier.com/content/article/pii/{pii}"

    try:
        r = requests.get(
            url,
            headers={
                "X-ELS-APIKey": ELSEVIER_API_KEY,
                "Accept": "application/json",
            },
            params={
                "view": "META_ABS"
            },
            timeout=30
        )

        print(f"   Metadata Status : {r.status_code}")

        if r.status_code != 200:
            print("   ❌ Failed to retrieve metadata.")
            return False

        data = r.json()

        # ── Try extracting OA fields ─────────────────────────────
        coredata = data.get("full-text-retrieval-response", {}) \
                       .get("coredata", {})

        openaccess = coredata.get("openaccess")

        print(f"   OpenAccess field : {openaccess}")

        # Elsevier usually uses:
        # 1 = OA
        # 0 = Non-OA

        if str(openaccess) == "1":
            print("   ✅ Paper is Open Access.")
            return True

        print("   ❌ Paper is NOT Open Access.")
        return False

    except Exception as e:
        print(f"   ❌ OA check failed: {e}")
        return False

def download_elsevier_by_pii(pii: str, title: str = "") -> bool:
    """
    Download full text PDF from Elsevier using PII.
    PII is extracted directly from ScienceDirect URL:
    https://www.sciencedirect.com/science/article/pii/S0308521X25000939
                                                        ↑ this part
    """
    # print(f"\n[Elsevier API — PII: {pii}]")

    # ── Check OA first ───────────────────────────────
    if not check_open_access(pii):
        print("   🚫 Skipping download because paper is not OA.")
        return False

    url = f"https://api.elsevier.com/content/article/pii/{pii}"
    # url = f"https://api.elsevier.com/content/article/pubmed_id/{pii}"

    # ── Try 1: Direct PDF ─────────────────────────────────────────────────
    try:
        print(f"   ⏳ Requesting PDF...")
        r = requests.get(
            url,
            headers={
                "X-ELS-APIKey" : ELSEVIER_API_KEY,
                "Accept"       : "application/pdf",
            },
            timeout=30,
            stream=True
        )
        print(f"   Status       : {r.status_code}")
        print(f"   Content-Type : {r.headers.get('Content-Type', '')}")

        if r.status_code == 200 and "pdf" in r.headers.get("Content-Type", ""):
            filename = sanitize_filename(title or f"elsevier_{pii}") + ".pdf"
            filepath = os.path.join(DOWNLOAD_FOLDER, filename)
            with open(filepath, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            size_kb = os.path.getsize(filepath) / 1024
            if size_kb < 10:
                os.remove(filepath)
                print(f"   ⚠️  File too small — not a real PDF.")
                return False
            print(f"   ✅ Saved ({size_kb:.1f} KB): {filepath}")
            return True

        # Common errors
        if r.status_code == 401:
            print(f"   ❌ Invalid API key.")
        elif r.status_code == 403:
            print(f"   ❌ No access — paper is paywalled.")
            print(f"      Free API key only works for Open Access papers.")
        elif r.status_code == 404:
            print(f"   ❌ PII not found in Elsevier database.")
        else:
            print(f"   ❌ Unexpected: {r.status_code} — {r.text[:200]}")

    except Exception as e:
        print(f"   ❌ Request failed: {e}")
        return False

    # ── Try 2: XML fallback — extract PDF link from response ──────────────
    print(f"   ↪ Trying XML to find embedded PDF link...")
    try:
        r2 = requests.get(
            url,
            headers={
                "X-ELS-APIKey" : ELSEVIER_API_KEY,
                "Accept"       : "application/xml",
            },
            timeout=30
        )
        if r2.status_code == 200:
            pdf_link = re.search(r'https://[^\s"<>]+\.pdf[^\s"<>]*', r2.text)
            if pdf_link:
                pdf_url = pdf_link.group(0)
                print(f"   📄 Found PDF link: {pdf_url}")
                r3 = requests.get(
                    pdf_url,
                    headers={"X-ELS-APIKey": ELSEVIER_API_KEY},
                    timeout=30, stream=True
                )
                if r3.status_code == 200 and "pdf" in r3.headers.get("Content-Type", ""):
                    filename = sanitize_filename(title or f"elsevier_{pii}") + ".pdf"
                    filepath = os.path.join(DOWNLOAD_FOLDER, filename)
                    with open(filepath, "wb") as f:
                        for chunk in r3.iter_content(8192):
                            if chunk:
                                f.write(chunk)
                    size_kb = os.path.getsize(filepath) / 1024
                    print(f"   ✅ Saved ({size_kb:.1f} KB): {filepath}")
                    return True
            else:
                print(f"   ⚠️  No PDF link found in XML.")
    except Exception as e:
        print(f"   ❌ XML fallback failed: {e}")

    return False


def get_elsevier_references(pii: str) -> list[dict]:
    url = f"https://api.elsevier.com/content/article/pii/{pii}"
    try:
        r = requests.get(url,
            headers={"X-ELS-APIKey": ELSEVIER_API_KEY, "Accept": "application/json"},
            params={"field": "references"}, timeout=15)
        if r.status_code != 200:
            return []
        raw_refs = (r.json()
                    .get("full-text-retrieval-response", {})
                    .get("item", {}).get("bibrecord", {})
                    .get("tail", {}).get("bibliography", {})
                    .get("reference", []))
        if isinstance(raw_refs, dict):
            raw_refs = [raw_refs]
        refs = []
        for ref in raw_refs:
            entry = {}
            for id_item in (ref.get("ref-info", {}).get("refd-itemidlist", {}).get("itemid", [])):
                if not isinstance(id_item, dict):
                    continue
                if id_item.get("@idtype", "").lower() == "doi":
                    entry["doi"] = id_item.get("#text", "")
                if id_item.get("@idtype", "").lower() == "pii":
                    entry["pii"] = id_item.get("#text", "")
            title_block = ref.get("ref-info", {}).get("ref-title", {})
            entry["title"] = title_block.get("ref-titletext", "") if isinstance(title_block, dict) else ""
            refs.append(entry)
        print(f"   [Elsevier refs] {len(refs)} references found for PII {pii}")
        return refs
    except Exception as e:
        print(f"   [Elsevier refs] Error: {e}")
        return []

# ── Standalone test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    download_elsevier_by_pii(
        pii   = "S0308521X25000939",
        # pii = "S0378112717310927",
        # pii = "PMC11396889",
        title = "paper"
    )