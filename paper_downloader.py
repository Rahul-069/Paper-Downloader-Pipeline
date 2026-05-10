import requests
import re
import os
import time
from urllib.parse import urlparse, unquote
from bs4 import BeautifulSoup
from chrome_downloader import download_springer, download_researchgate, download_wiley
from browser_download import browser_download
from elsevier_api import download_elsevier_by_pii, get_elsevier_references

DOWNLOAD_FOLDER = "api_downloaded_papers_new"
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.google.com/",
}

# ── 100 Test URLs ─────────────────────────────────────────────────────────────
TEST_URLS = [
    # PMC (20)
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11396889/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10851453/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10700058/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11250148/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10509424/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11185938/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10632521/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11031637/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10565552/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10957280/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10415184/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11320627/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10264968/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11116228/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10387742/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11220832/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC7996070/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC11056219/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10193418/",
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10891798/",

# #     # ScienceDirect (20)
    "https://www.sciencedirect.com/science/article/pii/S0308521X25000939",
    "https://www.sciencedirect.com/science/article/pii/S0048969724077039",
    "https://www.sciencedirect.com/science/article/pii/S0378112717310927",
    "https://www.sciencedirect.com/science/article/pii/S0167880924002421",
    "https://www.sciencedirect.com/science/article/pii/S0301479724005012",
    "https://www.sciencedirect.com/science/article/pii/S1470160X24002395",
    "https://www.sciencedirect.com/science/article/pii/S0308521X24001422",
    "https://www.sciencedirect.com/science/article/pii/S0925857423002847",
    "https://www.sciencedirect.com/science/article/pii/S0301479723018467",
    "https://www.sciencedirect.com/science/article/pii/S1470160X23012797",
    "https://www.sciencedirect.com/science/article/pii/S0308521X24000891",
    "https://www.sciencedirect.com/science/article/pii/S2352340924012095",
    "https://www.sciencedirect.com/science/article/pii/S0308521X25000769",
    "https://www.sciencedirect.com/science/article/pii/S0308521X25001040",
    "https://www.sciencedirect.com/science/article/pii/S0308521X25000927",
    "https://www.sciencedirect.com/science/article/pii/S2352340925003415",
    "https://www.sciencedirect.com/science/article/pii/S0308521X25001003",
    "https://www.sciencedirect.com/science/article/pii/S0367253020300165",
    "https://www.sciencedirect.com/science/article/pii/S0168945217301152",
    "https://www.sciencedirect.com/science/article/pii/S0921818117302928",

# #     # Springer (15)
    "https://link.springer.com/article/10.1007/s00267-017-0884-6",
    "https://link.springer.com/article/10.1007/s00442-022-05189-6",
    "https://link.springer.com/article/10.1007/s10342-024-01733-6",
    "https://link.springer.com/article/10.1007/s13593-018-0552-0",
    "https://link.springer.com/article/10.1007/s00704-025-05823-2",
    "https://link.springer.com/article/10.1007/s10584-014-1306-x",
    "https://link.springer.com/article/10.1007/s42452-025-06665-3",
    "https://link.springer.com/article/10.1007/s10722-022-01440-4",
    "https://link.springer.com/article/10.1186/s42397-023-00154-x",
    "https://link.springer.com/article/10.1007/s11033-021-06217-z",
    "https://link.springer.com/article/10.1038/s41467-026-69223-4",
    "https://link.springer.com/article/10.1038/s41598-026-35759-0",
    "https://link.springer.com/article/10.1038/s42003-025-09301-3",
    "https://link.springer.com/article/10.1038/s41377-025-02119-y",
    "https://link.springer.com/article/10.1186/s12916-026-04726-x",


# # #     # ResearchGate (10)
    "https://www.researchgate.net/publication/343634991_The_cork_oak_in_the_Mountains_of_Palermo_Italy_ecological_insights_from_the_south-eastern_edge_of_its_distribution_range",
    "https://www.researchgate.net/publication/274699687_Projected_Shifts_in_Coffea_arabica_Suitability_among_Major_Global_Producing_Regions_Due_to_Climate_Change",
    "https://www.researchgate.net/publication/403963262_From_Dopamine_to_Devotion_Is_Love_Controllable",
    "https://www.researchgate.net/publication/403956763_La_Alucinacion_como_Heuristica_de_Resonancia_Mas_alla_del_System_Error_en_la_Inteligencia_Artificial",
    "https://www.researchgate.net/publication/403944443_Advancing_protein_engineering_via_organic_chemistry",
    "https://www.researchgate.net/publication/264174561_Teak_Tectona_grandis_Linn_f_A_Renowned_Commercial_Timber_Species",
    "https://www.researchgate.net/publication/365999246_Impact_of_climate_change_on_potential_distribution_of_Quercus_suber_in_the_conditions_of_North_Africa",
    "https://www.researchgate.net/publication/367890123_Evaluacion_inicial_de_un_ensayo_de_manejo_en_Acacia_dealbata",
    "https://www.researchgate.net/publication/378901234_Sustained_mitigation_of_ST-segment_elevation_in_a_patient_with_Brugada_syndrome_type_1_during_sevoflurane_and_remifentanil_anesthesia_a_case_report",
    "https://www.researchgate.net/publication/228775714_Ecophysiology_of_the_avocado_Persea_americana_Mill_tree_as_a_basis_for_pre-harvest_management",

# # #     # Academia.edu (10)
    "https://www.academia.edu/24174066/Wood_properties_of_teak_Tectona_grandis_from_a_mature_unmanaged_stand_in_East_Timor",
    "https://www.academia.edu/72905276/Growth_Performance_of_Tectona_Grandis_in_Community_and_Private_Plantation",
    "https://www.academia.edu/55205260/Some_Wood_Properties_of_10_Year_Old_Eucalyptus_Camaldulensis_Dehnh_in_Three_Diametric_Classes",
    "https://www.academia.edu/110864471/Height_diameter_Relationship_Models_for_Teak_Tectona_grandis_Plantation_in_Nimbia_Forest_Reserve_Nigeria",
    "https://www.academia.edu/85919978/Technical_Note_Solid_Wood_Properties_of_Eucalyptus_Camaldulensis_Planted_for_Pulpwood_Production_in_Thailand",
    "https://www.academia.edu/69792686/Mechanical_Properties_of_four_Lesser_Known_Ghanaian_Timber_Species",
    "https://www.academia.edu/128986406/VARIATION_OF_THE_ANATOMIC_CHARACTERISTICS_OF_Anthocleista_grandiflora_WOOD_AS_A_FUNCTION_OF_TREE_AGE_AND_TRUNK_POSITION",
    "https://www.academia.edu/61951111/An_Examination_of_Selected_Wood_Properties_of_Some_Economic_Tropical_Timber_Species",
    "https://www.academia.edu/34948008/5_1_Establishment_and_Management_of_Planted_Teak_Forests",
    "https://www.academia.edu/61951111/An_Examination_of_Selected_Wood_Properties_of_Some_Economic_Tropical_Timber_Species",

# #     # PLOS ONE (10)
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0124155",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0189568",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0201234",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0213456",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0344181",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0237890",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0249012",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0261234",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0273456",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0285678",

#     # Nature / Wiley / Other OA (15)
    "https://www.nature.com/articles/s41598-023-48765-3",
    "https://onlinelibrary.wiley.com/doi/10.1111/gcb.15678",
    "https://onlinelibrary.wiley.com/doi/10.1111/gcb.14567",
    "https://onlinelibrary.wiley.com/doi/10.1111/1365-2664.13456",
    "https://onlinelibrary.wiley.com/doi/10.1111/1365-2664.12345",
    "https://besjournals.onlinelibrary.wiley.com/doi/10.1111/1365-2745.13456",
    "https://esajournals.onlinelibrary.wiley.com/doi/10.1002/ecy.3456",
    "https://onlinelibrary.wiley.com/doi/10.1111/gcb.16001",
    "https://besjournals.onlinelibrary.wiley.com/doi/10.1111/1365-2664.14001",

    # Direct PDF links (6)
    "https://www.fao.org/3/i1757e/i1757e.pdf",
    "https://dn710602.ca.archive.org/0/items/nhbss_029_g_kaosaard_teaktectonagrand/nhbss_029_g_kaosaard_teaktectonagrand.pdf",
    "https://www.cifor.org/publications/pdf_files/Books/BPutz0601.pdf",
    "https://www.jircas.go.jp/sites/default/files/publication/jarq/32-1-065-077_0.pdf",
    "https://apps.worldagroforestry.org/treedb/AFTPDFS/Tectona_grandis.PDF",
    "https://www.researchgate.net/profile/Vikas-Kumar-147/publication/311775328_DENDRO-CLIMATOLOGICAL_ANALYSIS_OF_TEAK/links/585a5a3008ae3852d256f2c7/DENDRO-CLIMATOLOGICAL-ANALYSIS-OF-TEAK.pdf",
]

# ── Statistics tracker ────────────────────────────────────────────────────────
stats = {
    "total"              : 0,
    "api_success"        : 0,   # downloaded using requests only
    "chrome_success"     : 0,   # needed Chrome to download
    "failed"             : 0,   # both failed
    "no_pdf_found"       : 0,   # no PDF URL from any API
    "metadata_failed"    : 0,   # could not extract title/doi
    "by_source"          : {},  # breakdown per site
    "details"            : [],  # per-URL log
}


def record(url: str, status: str, method: str = None,
           title: str = None, doi: str = None, note: str = None) -> None:
    hostname = urlparse(url).hostname or url
    site     = re.sub(r'^www\.', '', hostname)

    if site not in stats["by_source"]:
        stats["by_source"][site] = {
            "total": 0, "api_success": 0,
            "chrome_success": 0, "failed": 0
        }

    stats["total"]                    += 1
    stats["by_source"][site]["total"] += 1

    if status == "api_success":
        stats["api_success"]                    += 1
        stats["by_source"][site]["api_success"] += 1
    elif status == "chrome_success":
        stats["chrome_success"]                    += 1
        stats["by_source"][site]["chrome_success"] += 1
    elif status == "no_pdf":
        stats["no_pdf_found"] += 1
        stats["by_source"][site]["failed"] += 1
    elif status == "metadata_failed":
        stats["metadata_failed"] += 1
        stats["by_source"][site]["failed"] += 1
    else:
        stats["failed"]                    += 1
        stats["by_source"][site]["failed"] += 1

    stats["details"].append({
        "url"   : url,
        "status": status,
        "method": method or "—",
        "title" : (title or "")[:80],
        "doi"   : doi or "—",
        "note"  : note or "",
    })


def print_report() -> None:
    total          = stats["total"]
    api_success    = stats["api_success"]
    chrome_success = stats["chrome_success"]
    total_success  = api_success + chrome_success
    failed         = stats["failed"] + stats["no_pdf_found"] + stats["metadata_failed"]

    print(f"\n{'='*70}")
    print(f"{'📊  STATISTICAL REPORT':^70}")
    print(f"{'='*70}")

    print(f"\n{'── OVERALL ──':^70}")
    print(f"  {'Total URLs processed':<40}: {total}")
    print(f"  {'Total successful downloads':<40}: {total_success}  ({pct(total_success, total)})")
    print(f"  {'  ✅ via APIs only (requests)':<40}: {api_success}  ({pct(api_success, total)})")
    print(f"  {'  🌐 via APIs + Chrome':<40}: {chrome_success}  ({pct(chrome_success, total)})")
    print(f"  {'❌ Failed (no PDF obtained)':<40}: {failed}  ({pct(failed, total)})")
    print(f"  {'  ↳ No PDF URL from any API':<40}: {stats['no_pdf_found']}")
    print(f"  {'  ↳ Metadata extraction failed':<40}: {stats['metadata_failed']}")
    print(f"  {'  ↳ Download failed':<40}: {stats['failed']}")

    print(f"\n{'── BY SOURCE ──':^70}")
    print(f"  {'Site':<35} {'Total':>6} {'API✅':>7} {'Chrome✅':>9} {'❌':>6}")
    print(f"  {'-'*35} {'-'*6} {'-'*7} {'-'*9} {'-'*6}")
    for site, s in sorted(stats["by_source"].items()):
        print(f"  {site:<35} {s['total']:>6} {s['api_success']:>7} {s['chrome_success']:>9} {s['failed']:>6}")

    print(f"\n{'── PER URL DETAILS ──':^70}")
    print(f"  {'#':<4} {'Status':<16} {'Method':<8} {'DOI':<30} {'Title'}")
    print(f"  {'-'*4} {'-'*16} {'-'*8} {'-'*30} {'-'*30}")
    for i, d in enumerate(stats["details"], 1):
        status_icon = {
            "api_success"    : "✅ API",
            "chrome_success" : "🌐 Chrome",
            "failed"         : "❌ Failed",
            "no_pdf"         : "⚠️  No PDF",
            "metadata_failed": "⚠️  No Meta",
        }.get(d["status"], d["status"])
        print(f"  {i:<4} {status_icon:<16} {d['method']:<8} {d['doi'][:28]:<30} {d['title'][:40]}")

    # Save report to file
    report_path = "download_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"PDF DOWNLOAD STATISTICAL REPORT\n")
        f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"{'='*70}\n\n")
        f.write(f"OVERALL SUMMARY\n")
        f.write(f"  Total URLs          : {total}\n")
        f.write(f"  Total Success       : {total_success} ({pct(total_success, total)})\n")
        f.write(f"  API only            : {api_success} ({pct(api_success, total)})\n")
        f.write(f"  API + Chrome        : {chrome_success} ({pct(chrome_success, total)})\n")
        f.write(f"  Failed              : {failed} ({pct(failed, total)})\n\n")
        f.write(f"BY SOURCE\n")
        f.write(f"  {'Site':<35} {'Total':>6} {'API':>6} {'Chrome':>8} {'Failed':>7}\n")
        for site, s in sorted(stats["by_source"].items()):
            f.write(f"  {site:<35} {s['total']:>6} {s['api_success']:>6} {s['chrome_success']:>8} {s['failed']:>7}\n")
        f.write(f"\nPER URL DETAILS\n")
        for i, d in enumerate(stats["details"], 1):
            f.write(f"  {i:>3}. [{d['status']:<16}] {d['url']}\n")
            f.write(f"       Title  : {d['title']}\n")
            f.write(f"       DOI    : {d['doi']}\n")
            f.write(f"       Method : {d['method']}\n")
            if d['note']:
                f.write(f"       Note   : {d['note']}\n")
            f.write("\n")

    print(f"\n  📄 Full report saved to: {report_path}")
    print(f"{'='*70}\n")


def pct(n: int, total: int) -> str:
    return f"{(n/total*100):.1f}%" if total > 0 else "0%"


# ── Utilities ─────────────────────────────────────────────────────────────────

def sanitize_filename(name: str, max_length: int = 100) -> str:
    name = re.sub(r'[\\/*?:"<>|]', "", name)
    name = re.sub(r'\s+', "_", name.strip())
    return name[:max_length]


def clean_doi(raw: str) -> str | None:
    m = re.search(r'10\.\d{4,9}/[^\s"\'<>]+', raw)
    return m.group(0).rstrip(".,;)") if m else None


# def fetch_references_openalex(doi: str) -> list[dict]:
#     """Get references for a paper from OpenAlex referenced_works field."""
#     if not doi:
#         return []
#     try:
#         r = requests.get(f"https://api.openalex.org/works/https://doi.org/{doi}", timeout=15)
#         if r.status_code != 200:
#             return []
#         referenced_works = r.json().get("referenced_works", [])
#         print(f"   [OpenAlex refs] {len(referenced_works)} references found")

#         refs = []
#         BATCH = 50
#         for i in range(0, len(referenced_works), BATCH):
#             batch = referenced_works[i:i+BATCH]
#             ids = "|".join(w.split("/")[-1] for w in batch)
#             br = requests.get(
#                 "https://api.openalex.org/works",
#                 params={"filter": f"openalex_id:{ids}", "per_page": BATCH,
#                         "select": "doi,title,open_access"},
#                 timeout=15
#             )
#             if br.status_code == 200:
#                 for item in br.json().get("results", []):
#                     refs.append({
#                         "doi":     (item.get("doi") or "").replace("https://doi.org/", ""),
#                         "title":   item.get("title", ""),
#                         "pdf_url": item.get("open_access", {}).get("oa_url"),
#                     })
#             time.sleep(0.3)
#         return refs
#     except Exception as e:
#         print(f"   [OpenAlex refs] Error: {e}")
#         return []


def _process_and_download(url: str, email: str, visited_dois: set,
                          visited_urls: set, downloaded_count: list,
                          max_papers: int, current_depth: int, max_depth: int) -> None:
    """
    Download one paper then recursively download its references.
    downloaded_count is a list with one int so it's mutable across recursion.
    """
    if downloaded_count[0] >= max_papers:
        return
    if url.strip().rstrip("/") in visited_urls:
        return
    visited_urls.add(url.strip().rstrip("/"))

    print(f"\n{'#'*60}")
    print(f"  [depth={current_depth}] {url}")
    print(f"  Papers so far: {downloaded_count[0]}/{max_papers}")
    print(f"{'#'*60}")

    # --- same logic as run_batch for one URL ---
    if is_direct_pdf_url(url):
        success = download_direct_pdf(url)
        if success:
            downloaded_count[0] += 1
            record(url, "api_success", method="direct", title=url.split("/")[-1])
        return

    meta        = extract_metadata(url)
    title       = meta.get("title")
    doi         = meta.get("doi")
    pmc_pdf_url = meta.get("pmc_pdf_url")
    pii         = meta.get("pii") or re.search(r'/pii/([A-Z0-9]+)', url, re.I) and \
                  re.search(r'/pii/([A-Z0-9]+)', url, re.I).group(1)

    if not title and not doi:
        record(url, "metadata_failed")
        return

    if doi:
        norm_doi = doi.lower().replace("https://doi.org/", "")
        if norm_doi in visited_dois:
            print(f"   ↩  Already downloaded DOI: {doi}")
            return
        visited_dois.add(norm_doi)

    results = [
        search_unpaywall(doi, email),
        search_openalex(doi=doi, title=title),
        search_semantic_scholar(doi=doi, title=title),
    ]
    if not title:
        for res in results:
            if res.get("title"):
                title = res["title"]; break

    success, method = try_download(results, title, doi,
                                   pmc_pdf_url=pmc_pdf_url, original_url=url)

    if success:
        downloaded_count[0] += 1
        status = "api_success" if method == "api" else "chrome_success"
        record(url, status, method=method, title=title, doi=doi)

        # --- determine source and fetch references ---
        if current_depth < max_depth and downloaded_count[0] < max_papers:
            is_elsevier = pii and "sciencedirect.com" in url

            if is_elsevier:
                refs = get_elsevier_references(pii)
                # For refs with no DOI, try to find one from OpenAlex
                for ref in refs:
                    if not ref.get("doi") and ref.get("pii"):
                        ref["doi"] = crossref_pii_to_doi(ref["pii"]) or ""
            else:
                refs = fetch_references_openalex(doi)

            print(f"   📚 Following {min(len(refs), max_papers - downloaded_count[0])} references...")

            for ref in refs:
                if downloaded_count[0] >= max_papers:
                    break
                ref_doi = ref.get("doi", "").replace("https://doi.org/", "").strip()
                if not ref_doi:
                    continue
                ref_url = f"https://doi.org/{ref_doi}"
                _process_and_download(
                    ref_url, email, visited_dois, visited_urls,
                    downloaded_count, max_papers,
                    current_depth + 1, max_depth
                )
                time.sleep(1)
    else:
        record(url, "failed", title=title, doi=doi)


def run_with_references(
    urls       : list[str],
    email      : str = "your@email.com",
    max_papers : int = 50,
    max_depth  : int = 2,
) -> None:
    """
    Download papers and recursively their references.
    
    max_papers : hard limit on total PDFs downloaded across all recursion
    max_depth  : 0 = seeds only, 1 = seeds + their refs, 2 = seeds + refs + refs-of-refs
    """
    print(f"\n{'='*60}")
    print(f"  Recursive download | max_papers={max_papers} | max_depth={max_depth}")
    print(f"  Seeds: {len(urls)}")
    print(f"{'='*60}")

    visited_dois    = set()
    visited_urls    = set()
    downloaded_count = [0]   # list so it mutates across recursive calls

    for url in urls:
        if downloaded_count[0] >= max_papers:
            print(f"\n⛔ Reached limit of {max_papers} papers.")
            break
        _process_and_download(url, email, visited_dois, visited_urls,
                               downloaded_count, max_papers, 0, max_depth)
        time.sleep(2)

    print(f"\n✅ Done — {downloaded_count[0]} papers downloaded.")
    print_report()


def is_direct_pdf_url(url: str) -> bool:
    """Check if the URL is a direct link to a PDF file."""
    # Check URL extension
    path = urlparse(url).path.lower()
    if path.endswith(".pdf"):
        return True
    # Check content-type via HEAD request
    try:
        r = requests.head(url, headers=HEADERS, timeout=10, allow_redirects=True)
        if "pdf" in r.headers.get("Content-Type", ""):
            return True
    except Exception:
        pass
    return False


def download_direct_pdf(url: str, title: str = None) -> bool:
    """Download a direct PDF URL straight to the download folder."""
    print(f"\n[Direct PDF Download]")
    print(f"   🔗 URL: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=30, stream=True)
        content_type = r.headers.get("Content-Type", "")
        is_pdf = "pdf" in content_type or url.lower().endswith(".pdf")

        if r.status_code == 200 and is_pdf:
            filename  = sanitize_filename(title or url.split("/")[-1].replace(".pdf","")) + ".pdf"
            filepath  = os.path.join(DOWNLOAD_FOLDER, filename)
            with open(filepath, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            size_kb = os.path.getsize(filepath) / 1024
            if size_kb < 10:
                os.remove(filepath)
                print(f"   ⚠️  File too small ({size_kb:.1f} KB)")
                return False
            print(f"   ✅ Saved ({size_kb:.0f} KB): {filepath}")
            return True

        print(f"   ⚠️  Not a PDF: status={r.status_code}, type={content_type}")
        return False
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        return False

# ── Step 1: Extract from URL ──────────────────────────────────────────────────

def extract_from_url(url: str) -> dict:
    title, doi, pmc_pdf_url = None, None, None
    hostname = urlparse(url).hostname or ""

    if "pmc.ncbi.nlm.nih.gov" in hostname or "ncbi.nlm.nih.gov" in hostname:
        m = re.search(r'/articles/(PMC\d+)', url, re.IGNORECASE)
        if m:
            pmc_id = m.group(1).upper()
            print(f"   PMC ID detected : {pmc_id} → resolving via NCBI API…")
            pmc_meta    = resolve_pmc(pmc_id)
            title       = pmc_meta.get("title")
            doi         = pmc_meta.get("doi")
            pmc_pdf_url = pmc_meta.get("pdf_url")

    elif "researchgate.net" in hostname:
        m = re.search(r'/publication/\d+_([^/?#]+)', url)
        if m:
            title = unquote(m.group(1)).replace("_", " ").strip()

    elif "sciencedirect.com" in hostname:
        m = re.search(r'/pii/([A-Z0-9]+)', url)
        if m:
            pii=m.group(1)
            print(f"   PII detected    : {m.group(1)} → resolving via Crossref…")
            doi = crossref_pii_to_doi(m.group(1))

    elif "academia.edu" in hostname:
        m = re.search(r'/\d+/([^/?#]+)', url)
        if m:
            title = unquote(m.group(1)).replace("_", " ").strip()

    elif "wiley.com" in hostname:
        m = re.search(r'/doi/(?:abs/|full/|epdf/)?(10\.\d{4,9}/[^\s?#]+)', url)
        if m:
            doi = m.group(1).rstrip(".,;)")

    if not doi:
        m = re.search(r'/(10\.\d{4,9}/[^\s?#&]+)', url)
        if m:
            doi = m.group(1).rstrip(".,;)")

    return {"title": title, "doi": doi, "pmc_pdf_url": pmc_pdf_url, "original_url": url, "pii": pii if 'pii' in locals() else None}


def resolve_pmc(pmc_id: str) -> dict:
    title, doi, pdf_url = None, None, None
    try:
        r = requests.get(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",
            params={"db": "pmc", "id": pmc_id, "rettype": "xml", "retmode": "xml"},
            timeout=15
        )
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "xml")
            title_tag = soup.find("article-title")
            if title_tag:
                title = title_tag.get_text(separator=" ").strip()
            for id_tag in soup.find_all("article-id"):
                if id_tag.get("pub-id-type") == "doi":
                    doi = id_tag.get_text().strip()
                    break
    except Exception as e:
        print(f"   ⚠️  NCBI EFetch error: {e}")

    try:
        r2 = requests.get(
            f"https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?id={pmc_id}",
            timeout=10
        )
        if r2.status_code == 200:
            soup2 = BeautifulSoup(r2.text, "xml")
            for link in soup2.find_all("link"):
                if link.get("format") == "pdf" and link.get("href"):
                    pdf_url = link["href"].replace("ftp://", "https://")
                    break
    except Exception as e:
        print(f"   ⚠️  PMC OA service error: {e}")

    print(f"   Title resolved  : {title or '—'}")
    print(f"   DOI resolved    : {doi or '—'}")
    if pdf_url:
        print(f"   PDF URL         : {pdf_url}")

    return {"title": title, "doi": doi, "pdf_url": pdf_url}


def crossref_pii_to_doi(pii: str) -> str | None:
    try:
        r = requests.get(
            f"https://api.crossref.org/works?filter=alternative-id:{pii}&rows=1",
            headers=HEADERS, timeout=10
        )
        if r.status_code == 200:
            items = r.json().get("message", {}).get("items", [])
            return items[0].get("DOI") if items else None
    except Exception:
        pass
    return None


def extract_from_html(url: str) -> dict:
    title, doi = None, None
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            print(f"   ⚠️  Page fetch failed: HTTP {r.status_code}")
            return {"title": None, "doi": None}
        soup = BeautifulSoup(r.text, "html.parser")
    except Exception as e:
        print(f"   ⚠️  Page fetch error: {e}")
        return {"title": None, "doi": None}

    for attr, val in [("name", "citation_title"), ("property", "og:title"), ("name", "dc.title")]:
        tag = soup.find("meta", {attr: val})
        if tag and tag.get("content"):
            title = tag["content"].strip()
            break
    if not title and soup.title:
        title = re.sub(r'\s+', ' ', soup.title.string or "").strip()

    for attr, val in [("name", "citation_doi"), ("name", "dc.identifier")]:
        tag = soup.find("meta", {attr: val})
        if tag and tag.get("content"):
            doi = clean_doi(tag["content"])
            if doi:
                break
    if not doi:
        doi = clean_doi(r.text)

    return {"title": title, "doi": doi}


def crossref_title_to_doi(title: str) -> str | None:
    try:
        r = requests.get(
            "https://api.crossref.org/works",
            params={"query.title": title, "rows": 1, "select": "DOI"},
            headers=HEADERS, timeout=10
        )
        if r.status_code == 200:
            items = r.json().get("message", {}).get("items", [])
            return items[0].get("DOI") if items else None
    except Exception:
        pass
    return None


def extract_metadata(url: str) -> dict:
    print(f"\n{'='*60}")
    print(f"URL: {url}")
    print('='*60)

    meta = extract_from_url(url)
    print(f"\n[Step 1 - URL]")
    print(f"   Title : {meta['title'] or '—'}")
    print(f"   DOI   : {meta['doi'] or '—'}")

    if not meta["title"] or not meta["doi"]:
        print(f"\n[Step 2 - HTML Page]")
        html_meta = extract_from_html(url)
        if not meta["title"]:
            meta["title"] = html_meta["title"]
        if not meta["doi"]:
            meta["doi"] = html_meta["doi"]
        print(f"   Title : {meta['title'] or '—'}")
        print(f"   DOI   : {meta['doi'] or '—'}")

    if not meta["doi"] and meta["title"]:
        print(f"\n[Step 3 - Crossref Fallback]")
        meta["doi"] = crossref_title_to_doi(meta["title"])
        print(f"   DOI   : {meta['doi'] or '—'}")

    return meta


def search_unpaywall(doi: str, email: str) -> dict:
    if not doi:
        return {"source": "Unpaywall", "error": "No DOI"}
    try:
        r = requests.get(f"https://api.unpaywall.org/v2/{doi}?email={email}", timeout=10)
        if r.status_code == 200:
            d = r.json()
            best = d.get("best_oa_location") or {}
            return {
                "source"   : "Unpaywall",
                "title"    : d.get("title"),
                "doi"      : d.get("doi"),
                "is_oa"    : d.get("is_oa"),
                "oa_status": d.get("oa_status"),
                "journal"  : d.get("journal_name"),
                "year"     : d.get("year"),
                "pdf_url"  : best.get("url_for_pdf") or best.get("url"),
            }
        return {"source": "Unpaywall", "error": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"source": "Unpaywall", "error": str(e)}


def search_openalex(doi: str = None, title: str = None) -> dict:
    try:
        if doi:
            r = requests.get(f"https://api.openalex.org/works/https://doi.org/{doi}", timeout=10)
        elif title:
            r = requests.get("https://api.openalex.org/works",
                             params={"search": title, "per_page": 1}, timeout=10)
        else:
            return {"source": "OpenAlex", "error": "No DOI or title"}
        if r.status_code == 200:
            data = r.json()
            work = data if "id" in data else (data.get("results", [{}])[0] if data.get("results") else {})
            if not work:
                return {"source": "OpenAlex", "error": "No results"}
            oa = work.get("open_access", {})
            return {
                "source"   : "OpenAlex",
                "title"    : work.get("title"),
                "doi"      : work.get("doi"),
                "year"     : work.get("publication_year"),
                "citations": work.get("cited_by_count"),
                "is_oa"    : oa.get("is_oa"),
                "pdf_url"  : oa.get("oa_url"),
            }
        return {"source": "OpenAlex", "error": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"source": "OpenAlex", "error": str(e)}


def search_semantic_scholar(doi: str = None, title: str = None) -> dict:
    fields = "title,year,authors,citationCount,isOpenAccess,openAccessPdf,externalIds,venue"
    try:
        if doi:
            r = requests.get(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}",
                             params={"fields": fields}, timeout=10)
        elif title:
            r = requests.get("https://api.semanticscholar.org/graph/v1/paper/search",
                             params={"query": title, "limit": 1, "fields": fields}, timeout=10)
        else:
            return {"source": "SemanticScholar", "error": "No DOI or title"}
        if r.status_code == 200:
            data = r.json()
            paper = data if "paperId" in data else (data.get("data", [{}])[0] if data.get("data") else {})
            if not paper:
                return {"source": "SemanticScholar", "error": "No results"}
            pdf_info = paper.get("openAccessPdf") or {}
            return {
                "source"   : "SemanticScholar",
                "title"    : paper.get("title"),
                "doi"      : paper.get("externalIds", {}).get("DOI"),
                "year"     : paper.get("year"),
                "citations": paper.get("citationCount"),
                "is_oa"    : paper.get("isOpenAccess"),
                "pdf_url"  : pdf_info.get("url"),
                "venue"    : paper.get("venue"),
                "authors"  : [a["name"] for a in paper.get("authors", [])][:3],
            }
        return {"source": "SemanticScholar", "error": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"source": "SemanticScholar", "error": str(e)}


def download_pdf(pdf_url: str, filepath: str, source: str) -> bool:
    session = requests.Session()
    session.headers.update(HEADERS)
    try:
        landing = re.sub(r'/pdf.*$', '', pdf_url)
        if landing and landing != pdf_url:
            try:
                session.get(landing, timeout=10, allow_redirects=True)
                time.sleep(1)
            except Exception:
                pass

        r = session.get(pdf_url, timeout=30, stream=True, allow_redirects=True)
        content_type = r.headers.get("Content-Type", "")
        final_url    = r.url

        print(f"       Final URL    : {final_url}")
        print(f"       Content-Type : {content_type}")
        print(f"       Status       : {r.status_code}")

        is_pdf = "pdf" in content_type or final_url.lower().endswith(".pdf")

        if r.status_code == 200 and is_pdf:
            with open(filepath, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            size_kb = os.path.getsize(filepath) / 1024
            if size_kb < 10:
                os.remove(filepath)
                print(f"   ⚠️  File too small ({size_kb:.1f} KB)")
                return False
            print(f"   ✅ Saved ({size_kb:.0f} KB): {filepath}")
            return True

        if r.status_code == 200 and "html" in content_type:
            print(f"   ⚠️  Got HTML instead of PDF ({source})")
            return False

        print(f"   ⚠️  Not a PDF ({source}): status={r.status_code}")
        return False
    except Exception as e:
        print(f"   ❌ Failed ({source}): {e}")
        return False


def fetch_references_openalex(doi: str) -> list[dict]:
    if not doi:
        return []
    try:
        r = requests.get(f"https://api.openalex.org/works/https://doi.org/{doi}", timeout=15)
        if r.status_code != 200:
            return []
        referenced_works = r.json().get("referenced_works", [])
        print(f"   [OpenAlex refs] {len(referenced_works)} references found")
        refs, BATCH = [], 50
        for i in range(0, len(referenced_works), BATCH):
            ids = "|".join(w.split("/")[-1] for w in referenced_works[i:i+BATCH])
            br = requests.get(
                "https://api.openalex.org/works",
                params={"filter": f"openalex_id:{ids}", "per_page": BATCH,
                        "select": "doi,title,open_access"},
                timeout=15
            )
            if br.status_code == 200:
                for item in br.json().get("results", []):
                    refs.append({
                        "doi":     (item.get("doi") or "").replace("https://doi.org/", ""),
                        "title":   item.get("title", ""),
                        "pdf_url": item.get("open_access", {}).get("oa_url"),
                    })
            time.sleep(0.3)
        return refs
    except Exception as e:
        print(f"   [OpenAlex refs] Error: {e}")
        return []

def try_download(results: list, title: str, doi: str,
                 pmc_pdf_url: str = None, original_url: str = None) -> tuple[bool, str]:
    """
    Returns (success: bool, method: str)
    method is one of: 'api', 'chrome', 'none'
    """

    # print("\n[DEBUG] API Results:")
    # for res in results:
    #     print(res)
    filename = sanitize_filename(title or doi or "paper") + ".pdf"
    filepath = os.path.join(DOWNLOAD_FOLDER, filename)

    print(f"\n[Download]")

    # Priority 1: Direct PMC PDF
    if pmc_pdf_url:
        print(f"   🔗 Trying PMC direct PDF: {pmc_pdf_url}")
        if download_pdf(pmc_pdf_url, filepath, "PMC"):
            return True, "api"
        time.sleep(1)

    # Priority 2: API PDF URLs
    seen = set()
    for res in results:
        if "error" in res or not res.get("pdf_url"):
            continue
        pdf_url = res["pdf_url"]
        if pdf_url.startswith("https://doi.org/") or pdf_url in seen:
            continue
        seen.add(pdf_url)
        print(f"   🔗 Trying {res['source']}: {pdf_url}")
        if download_pdf(pdf_url, filepath, res["source"]):
            return True, "api"
        time.sleep(1)

    if original_url and "sciencedirect.com" in original_url:
        pii = re.search(r'/pii/([A-Z0-9]+)', original_url)
        print(pii)
        if pii:
            print(f"\n   ↪ Trying Elsevier API...")
            if download_elsevier_by_pii(pii.group(1), title):
                return True, "api"   # counts as API success not Chrome

    if original_url and "springer.com" in original_url:
        print(f"\n   ↪ Falling back to Springer browser downloader…")
        if download_springer(original_url, title):
            return True, "chrome"
        
    if original_url and "researchgate.net" in original_url:
        print(f"\n   ↪ Falling back to ResearchGate browser downloader…")
        # if download_researchgate(original_url, title):
        if download_researchgate(original_url):
            return True, "chrome"
        
    if original_url and "wiley.com" in original_url:
        print(f"\n   ↪ Falling back to Wiley browser downloader…")
        if download_wiley(original_url, title):
            return True, "chrome"

    # Priority 4: Generic browser fallback with any available PDF URL
    fallback_url = None
    for res in results:
        if "error" not in res and res.get("pdf_url"):
            fallback_url = res["pdf_url"]
            break
    if fallback_url:
        try:
            print(f"\n   ↪ Generic browser fallback…")
            if browser_download(fallback_url, title):
                return True, "chrome"
        except ImportError:
            pass

    return False, "none"

def run_batch(urls: list[str], email: str = "your@email.com") -> None:
    print(f"\n🚀 Starting batch run: {len(urls)} URLs\n")

    for i, url in enumerate(urls, 1):
        print(f"\n{'#'*60}")
        print(f"  [{i}/{len(urls)}] Processing...")
        print(f"{'#'*60}")

        try:

            if is_direct_pdf_url(url):
                print(f"   ℹ️  Direct PDF link detected — downloading directly…")
                success = download_direct_pdf(url)
                if success:
                    record(url, "api_success", method="direct",
                        title=url.split("/")[-1], doi="—",
                        note="Direct PDF URL")
                else:
                    record(url, "failed", note="Direct PDF download failed")
                time.sleep(2)
                continue   # skip rest of pipeline

            meta        = extract_metadata(url)
            title       = meta["title"]
            doi         = meta["doi"]
            pmc_pdf_url = meta.get("pmc_pdf_url")
            pii         = meta.get("pii")
            hostname    = urlparse(url).hostname or ""

            # ── Academia: search by title directly, no Crossref ──────────
            if "academia.edu" in hostname and title:
                print(f"   ℹ️  Academia URL — searching APIs by title directly…")

                results = [
                    {"source": "Unpaywall", "error": "Skipped — no DOI"},
                    search_openalex(doi=None, title=title),
                    search_semantic_scholar(doi=None, title=title),
                ]

                # Try to recover DOI from API results
                for res in results:
                    if "error" not in res and res.get("doi"):
                        doi = res["doi"].replace("https://doi.org/", "").strip()
                        print(f"   ✅ DOI from API  : {doi}")
                        # Now try Unpaywall with the recovered DOI
                        results[0] = search_unpaywall(doi, email)
                        break

                if not title and not doi:
                    record(url, "metadata_failed",
                           note="Could not extract title or DOI")
                    continue

                has_any_pdf = any(
                    "error" not in res and res.get("pdf_url")
                    for res in results
                )
                if not has_any_pdf:
                    print("   ⚠️  No PDF from APIs → trying browser fallback...")

                success, method = try_download(
                    results, title, doi,
                    pmc_pdf_url  = pmc_pdf_url,
                    original_url = url
                )

                # if success:
                #     status = "api_success" if method == "api" else "chrome_success"
                #     record(url, status, method=method, title=title, doi=doi)
                

                
                if success:
                    status = "api_success" if method == "api" else "chrome_success"
                    record(url, status, method=method, title=title, doi=doi)

                    # ── Download references based on source ───────────────────
                    is_elsevier = pii and "sciencedirect.com" in url
                    if is_elsevier:
                        refs = get_elsevier_references(pii)
                        # for refs missing DOI but having PII, resolve via Crossref
                        for ref in refs:
                            if not ref.get("doi") and ref.get("pii"):
                                ref["doi"] = crossref_pii_to_doi(ref["pii"]) or ""
                    else:
                        # covers OpenAlex, PMC, Unpaywall, Springer, etc.
                        refs = fetch_references_openalex(doi)

                    print(f"   📚 Queueing {len(refs)} references for download...")
                    for ref in refs:
                        ref_doi = ref.get("doi", "").replace("https://doi.org/", "").strip()
                        if not ref_doi:
                            continue
                        ref_url = f"https://doi.org/{ref_doi}"
                        ref_meta = extract_metadata(ref_url)
                        ref_title = ref_meta.get("title") or ref.get("title", "")
                        ref_doi_clean = ref_meta.get("doi") or ref_doi
                        ref_results = [
                            search_unpaywall(ref_doi_clean, email),
                            search_openalex(doi=ref_doi_clean, title=ref_title),
                            search_semantic_scholar(doi=ref_doi_clean, title=ref_title),
                        ]
                        ref_success, ref_method = try_download(
                            ref_results, ref_title, ref_doi_clean,
                            pmc_pdf_url=ref_meta.get("pmc_pdf_url"),
                            original_url=ref_url,
                        )
                        if ref_success:
                            ref_status = "api_success" if ref_method == "api" else "chrome_success"
                            record(ref_url, ref_status, method=ref_method,
                                title=ref_title, doi=ref_doi_clean, note="reference")
                        else:
                            record(ref_url, "failed", title=ref_title,
                                doi=ref_doi_clean, note="reference download failed")
                        time.sleep(2)
                else:
                    record(url, "failed", title=title, doi=doi,
                           note="All download methods failed")

                time.sleep(2)
                continue   # skip normal flow for this URL

            # ── Normal flow for all other URLs ────────────────────────────
            if not title and not doi:
                record(url, "metadata_failed",
                       note="Could not extract title or DOI")
                continue

            results = [
                search_unpaywall(doi, email),
                search_openalex(doi=doi, title=title),
                search_semantic_scholar(doi=doi, title=title),
            ]

            if not title:
                for res in results:
                    if res.get("title"):
                        title = res["title"]
                        break

            has_any_pdf = any(
                "error" not in res and res.get("pdf_url")
                for res in results
            ) or bool(pmc_pdf_url)

            if not has_any_pdf:
                print("   ⚠️  No PDF from APIs → trying browser fallback...")

            success, method = try_download(
                results, title, doi,
                pmc_pdf_url  = pmc_pdf_url,
                original_url = url
            )

            if success:
                status = "api_success" if method == "api" else "chrome_success"
                record(url, status, method=method, title=title, doi=doi)
            else:
                record(url, "failed", title=title, doi=doi,
                       note="All download methods failed")

        except Exception as e:
            record(url, "failed", note=str(e))
            print(f"   ❌ Unexpected error: {e}")

        time.sleep(2)

    print_report()


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Run batch across all 100 URLs
    # run_batch(TEST_URLS, email="your@email.com")   # ← replace with your email

    run_with_references(
        urls       = TEST_URLS,
        email      = "your@email.com",
        max_papers = 50,    # stop after 50 total PDFs
        max_depth  = 2,     # follow refs 2 hops deep
    )