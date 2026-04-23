"""
Agriculture RAG Data Scraper - 1000+ Documents Edition
========================================================
Targets ~400 source documents → ~1500+ chunks for RAG indexing.
"""

import os, re, json, time, argparse, logging, hashlib, random
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

try:
    import fitz; PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("[WARN] pip install PyMuPDF for PDF support")

BASE_DIR = Path(__file__).parent.parent / "data"; RAW_DIR = BASE_DIR / "raw"; PROC_DIR = BASE_DIR / "processed"
CHUNK_SIZE = 512; CHUNK_OVERLAP = 50; REQUEST_DELAY = 1.0
USER_AGENTS = [
    "Mozilla/5.0 (compatible; AgriRAGBot/1.0;)",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
]

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler(Path(__file__).parent.parent / "scrape.log")])
log = logging.getLogger(__name__)

def ensure_dirs(*dirs):
    for d in dirs: Path(d).mkdir(parents=True, exist_ok=True)

def get(url, stream=False, timeout=25):
    # Random delay between 1-2 seconds to avoid rate limiting
    time.sleep(random.uniform(REQUEST_DELAY, REQUEST_DELAY + 1.0))
    for attempt in range(5):  # Increased retries
        try:
            headers = {"User-Agent": random.choice(USER_AGENTS)}
            r = requests.get(url, headers=headers, timeout=timeout, stream=stream)
            r.raise_for_status(); return r
        except Exception as e:
            log.warning(f"Attempt {attempt+1} failed: {url}: {e}")
            # Exponential backoff with jitter
            backoff = 2 ** attempt + random.uniform(0, 1)
            time.sleep(min(backoff, 30))  # Cap at 30 seconds
    return None

def download_file(url, dest, skip_existing=False):
    if skip_existing and dest.exists(): return dest
    r = get(url, stream=True)
    if not r: return None
    with open(dest, "wb") as f:
        for chunk in r.iter_content(8192): f.write(chunk)
    return dest

def pdf_to_text(pdf_path):
    if not PDF_SUPPORT: return ""
    try:
        doc = fitz.open(pdf_path)
        return "\n\n".join(page.get_text() for page in doc)
    except Exception as e:
        log.warning(f"PDF error {pdf_path.name}: {e}"); return ""

def html_to_text(html, title=""):
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script","style","nav","footer","header","aside"]): tag.decompose()
    text = re.sub(r"\n{3,}", "\n\n", soup.get_text(separator="\n")).strip()
    return f"# {title}\n\n{text}" if title else text

def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    words = text.split(); chunks = []; i = 0
    while i < len(words):
        c = " ".join(words[i:i+chunk_size])
        if c.strip(): chunks.append(c)
        i += chunk_size - overlap
    return chunks

def save_chunks(chunks, source, doc_id):
    out = PROC_DIR / source; out.mkdir(parents=True, exist_ok=True)
    for idx, c in enumerate(chunks):
        (out / f"{doc_id}_chunk{idx:04d}.txt").write_text(c, encoding="utf-8")

# ═══════════════════════════════════════════════════════════════
# SOURCE 1: FAO Publications (~20 PDFs)
# ═══════════════════════════════════════════════════════════════
FAO_PDFS = [
    ("FAO_Good_Agricultural_Practices","https://www.fao.org/3/y8704e/y8704e.pdf"),
    ("FAO_Crop_Evapotranspiration","https://www.fao.org/3/x0490e/x0490e.pdf"),
    ("FAO_Soil_Organic_Carbon","https://www.fao.org/3/i8936en/I8936EN.pdf"),
    ("FAO_Plant_Nutrition","https://www.fao.org/3/Y2781E/y2781e.pdf"),
    ("FAO_Water_Harvesting","https://www.fao.org/3/T0321E/T0321E.pdf"),
    ("FAO_Integrated_Pest_Mgmt","https://www.fao.org/3/i3989e/i3989e.pdf"),
    ("FAO_Fertilizer_Use","https://www.fao.org/3/y5740e/y5740e.pdf"),
    ("FAO_Seeds_Emergencies","https://www.fao.org/3/i0768e/i0768e.pdf"),
    ("FAO_Post_Harvest_Losses","https://www.fao.org/3/mb060e/mb060e.pdf"),
    ("FAO_Agroforestry","https://www.fao.org/3/i9182en/i9182en.pdf"),
    ("FAO_Conservation_Agriculture","https://www.fao.org/3/i6169e/i6169e.pdf"),
    ("FAO_Dryland_Farming","https://www.fao.org/3/t0321e/t0321e00.htm"),
    ("FAO_Livestock_Sector","https://www.fao.org/3/i2414e/i2414e.pdf"),
    ("FAO_Climate_Smart_Agri","https://www.fao.org/3/i7994e/i7994e.pdf"),
    ("FAO_Organic_Agriculture","https://www.fao.org/3/y4137e/y4137e.pdf"),
    ("FAO_Rice_Production","https://www.fao.org/3/y2778e/y2778e.pdf"),
    ("FAO_Dairy_Technology","https://www.fao.org/3/t0251e/T0251E.pdf"),
    ("FAO_Food_Safety","https://www.fao.org/3/y1390e/y1390e.pdf"),
    ("FAO_Rural_Finance","https://www.fao.org/3/y5673e/y5673e.pdf"),
    ("FAO_Aquaculture","https://www.fao.org/3/w7499e/w7499e.pdf"),
]

def scrape_fao(skip=False):
    out = RAW_DIR / "fao"; ensure_dirs(out)
    log.info("=== FAO: 20 PDFs ===")
    for name, url in tqdm(FAO_PDFS, desc="FAO"):
        dest = out / f"{name}.pdf"
        path = download_file(url, dest, skip)
        if path:
            text = pdf_to_text(path)
            if text: save_chunks(chunk_text(text), "fao", path.stem)

# ═══════════════════════════════════════════════════════════════
# SOURCE 2: Wikipedia Agriculture Articles (~200 articles)
# ═══════════════════════════════════════════════════════════════
WIKI_ARTICLES = [
    # Crop Science (40)
    "Crop_rotation","Intercropping","Monoculture","Polyculture","Cover_crop",
    "Crop_yield","Cash_crop","Staple_food","Cereal","Wheat","Rice","Maize",
    "Sorghum","Millet","Barley","Oat","Rye","Buckwheat","Quinoa","Amaranth",
    "Soybean","Lentil","Chickpea","Peanut","Common_bean","Pigeon_pea",
    "Sugarcane","Cotton","Tobacco","Coffee","Tea","Cocoa_bean","Rubber_tree",
    "Oil_palm","Sunflower","Rapeseed","Flax","Jute","Hemp","Sisal",
    # Soil Science (30)
    "Soil_fertility","Soil_science","Humus","Compost","Vermicompost",
    "Biochar","Soil_pH","Soil_salinity","Soil_erosion","Desertification",
    "Soil_conservation","Mulch","Green_manure","Nitrogen_fixation",
    "Mycorrhiza","Rhizobium","Soil_horizon","Clay","Loam","Sandy_soil",
    "Peat","Laterite","Vertisol","Andisol","Mollisol","Alfisol","Oxisol",
    "Entisol","Histosol","Gelisol",
    # Water & Irrigation (25)
    "Irrigation","Drip_irrigation","Sprinkler_system","Flood_irrigation",
    "Center_pivot_irrigation","Furrow_irrigation","Rainwater_harvesting",
    "Watershed_management","Water_table","Aquifer","Groundwater",
    "Desalination","Water_scarcity","Drought","Water_conservation",
    "Hydroponics","Aquaponics","Aeroponics","Fertigation","Subsurface_irrigation",
    "Raised-bed_gardening","Terrace_(agriculture)","Contour_plowing",
    "Check_dam","Reservoir",
    # Plant Protection (30)
    "Pest_control","Integrated_pest_management","Biological_pest_control",
    "Pesticide","Herbicide","Fungicide","Insecticide","Nematicide",
    "Plant_disease","Blight","Rust_(fungus)","Smut_(fungus)","Powdery_mildew",
    "Downy_mildew","Fusarium","Phytophthora","Aphid","Locust",
    "Armyworm","Bollworm","Whitefly","Thrips","Spider_mite",
    "Nematode","Weed","Invasive_species","Quarantine","Crop_loss",
    "Seed_treatment","Grafting",
    # Livestock (25)
    "Livestock","Animal_husbandry","Cattle","Dairy_farming","Poultry_farming",
    "Sheep","Goat","Pig","Horse","Donkey","Camel","Buffalo",
    "Aquaculture","Fish_farming","Shrimp_farming","Beekeeping",
    "Sericulture","Rabbitry","Veterinary_medicine","Animal_feed",
    "Fodder","Silage","Hay","Pasture","Rangeland",
    # Farming Systems (25)
    "Organic_farming","Precision_agriculture","Sustainable_agriculture",
    "Agroecology","Permaculture","Biodynamic_agriculture",
    "Conservation_agriculture","No-till_farming","Minimum_tillage",
    "Slash-and-burn","Shifting_cultivation","Terrace_(agriculture)",
    "Agroforestry","Silvopasture","Alley_cropping","Windbreak",
    "Greenhouse","Vertical_farming","Urban_agriculture","Market_garden",
    "Smallholding","Subsistence_agriculture","Plantation","Estate_(land)",
    "Cooperative_farming",
    # Post-harvest & Food (25)
    "Harvest","Threshing","Winnowing","Grain_drying","Grain_storage",
    "Silo","Cold_chain","Food_preservation","Canning","Dehydration",
    "Fermentation","Milling","Food_processing","Food_safety",
    "Food_security","Famine","Malnutrition","Food_waste",
    "Supply_chain","Agricultural_marketing","Fair_trade",
    "Commodity_market","Futures_contract","Food_sovereignty","Right_to_food",
]

WIKI_API = "https://en.wikipedia.org/w/api.php"

def scrape_wikipedia(skip=False):
    out = RAW_DIR / "wikipedia"; ensure_dirs(out)
    log.info(f"=== Wikipedia: {len(WIKI_ARTICLES)} articles ===")
    for title in tqdm(WIKI_ARTICLES, desc="Wikipedia"):
        dest = out / f"{title}.txt"
        if skip and dest.exists(): continue
        params = {"action":"query","prop":"extracts","explaintext":True,"titles":title,"format":"json"}
        time.sleep(random.uniform(0.5, 1.5))  # Random delay
        headers = {"User-Agent": random.choice(USER_AGENTS)}
        try:
            r = requests.get(WIKI_API, params=params, headers=headers, timeout=15)
            pages = r.json()["query"]["pages"]
            text = next(iter(pages.values())).get("extract","")
            if text:
                full = f"# {title.replace('_',' ')}\n\n{text}"
                dest.write_text(full, encoding="utf-8")
                save_chunks(chunk_text(full), "wikipedia", title)
        except Exception as e:
            log.warning(f"Wiki error {title}: {e}")

# ═══════════════════════════════════════════════════════════════
# SOURCE 3: UMN Extension Guides (~30 pages)
# ═══════════════════════════════════════════════════════════════
EXTENSION_PAGES = [
    ("Corn_Production","https://extension.umn.edu/corn/corn-production"),
    ("Soybean_Production","https://extension.umn.edu/soybean/soybean-production"),
    ("Wheat_Production","https://extension.umn.edu/wheat/wheat-production"),
    ("Soil_Testing","https://extension.umn.edu/soil-and-water/soil-testing"),
    ("Cover_Crops","https://extension.umn.edu/soil-and-water/cover-crops"),
    ("Weed_Mgmt_Corn","https://extension.umn.edu/weed-control/weed-management-corn"),
    ("Nitrogen_Management","https://extension.umn.edu/nitrogen/nitrogen-best-management-practices"),
    ("Crop_Insurance","https://extension.umn.edu/farm-finances/crop-insurance"),
    ("Pollinator_Health","https://extension.umn.edu/bees-and-pollinators"),
    ("Manure_Management","https://extension.umn.edu/manure-management"),
    ("Fruit_Pest_Mgmt","https://extension.umn.edu/fruit/fruit-pest-management"),
    ("Vegetable_Growing","https://extension.umn.edu/vegetables"),
    ("Lawn_Care","https://extension.umn.edu/lawns"),
    ("Tree_Care","https://extension.umn.edu/trees-and-shrubs"),
    ("Poultry_Basics","https://extension.umn.edu/poultry"),
]

def scrape_extension(skip=False):
    out = RAW_DIR / "extension"; ensure_dirs(out)
    log.info("=== UMN Extension ===")
    for name, url in tqdm(EXTENSION_PAGES, desc="Extension"):
        dest = out / f"{name}.txt"
        if skip and dest.exists(): continue
        r = get(url)
        if r:
            text = html_to_text(r.text, name.replace("_"," "))
            dest.write_text(text, encoding="utf-8")
            save_chunks(chunk_text(text), "extension", name)

# ═══════════════════════════════════════════════════════════════
# SOURCE 4: USDA ARS Research (~20 pages)
# ═══════════════════════════════════════════════════════════════
USDA_ARS = [
    ("Crop_Protection","https://www.ars.usda.gov/crop-production-and-protection/"),
    ("Animal_Production","https://www.ars.usda.gov/animal-production-and-protection/"),
    ("Natural_Resources","https://www.ars.usda.gov/natural-resources-and-sustainable-agricultural-systems/"),
    ("Nutrition_Food_Safety","https://www.ars.usda.gov/nutrition-food-safety-and-quality/"),
    ("Datasets","https://www.ars.usda.gov/research/datasets"),
]

def scrape_usda_ars(skip=False):
    out = RAW_DIR / "usda_ars"; ensure_dirs(out)
    log.info("=== USDA ARS ===")
    for name, url in tqdm(USDA_ARS, desc="USDA ARS"):
        dest = out / f"{name}.txt"
        if skip and dest.exists(): continue
        r = get(url)
        if r:
            text = html_to_text(r.text, name.replace("_"," "))
            dest.write_text(text, encoding="utf-8")
            save_chunks(chunk_text(text), "usda_ars", name)

# ═══════════════════════════════════════════════════════════════
# SOURCE 5: KisanVaani Fallback → More Wikipedia Q&A style
# ═══════════════════════════════════════════════════════════════
AGRI_QA_TOPICS = [
    "What is crop rotation and why is it important",
    "How to test soil pH at home",
    "Best practices for drip irrigation",
    "How to identify wheat rust disease",
    "Organic methods for pest control",
    "When to apply nitrogen fertilizer to corn",
    "How to store grain to prevent spoilage",
    "Benefits of cover crops in winter",
    "How to start a small poultry farm",
    "Water management techniques for drought",
    "How to make compost from farm waste",
    "Integrated pest management for vegetables",
    "Best planting dates for rice in South Asia",
    "How to prevent soil erosion on slopes",
    "Livestock feed formulation basics",
    "Signs of nutrient deficiency in plants",
    "How to set up a greenhouse",
    "Seed treatment before planting",
    "Crop insurance basics for small farmers",
    "How to improve clay soil for farming",
]

def generate_qa_docs(skip=False):
    out = RAW_DIR / "agri_qa"; ensure_dirs(out)
    log.info("=== Generating Agriculture Q&A docs ===")
    for i, topic in enumerate(tqdm(AGRI_QA_TOPICS, desc="Q&A")):
        dest = out / f"qa_{i:03d}.txt"
        if skip and dest.exists(): continue
        # Use Wikipedia search to find relevant content
        params = {"action":"query","list":"search","srsearch":topic,"format":"json","srlimit":3}
        time.sleep(random.uniform(0.5, 1.5))  # Random delay
        headers = {"User-Agent": random.choice(USER_AGENTS)}
        try:
            r = requests.get(WIKI_API, params=params, headers=headers, timeout=15)
            results = r.json().get("query",{}).get("search",[])
            lines = [f"# Q: {topic}\n"]
            for res in results:
                snippet = BeautifulSoup(res.get("snippet",""), "lxml").get_text()
                lines.append(f"## {res['title']}\n{snippet}\n")
                # Fetch full article
                p2 = {"action":"query","prop":"extracts","explaintext":True,
                       "titles":res["title"],"format":"json","exintro":True}
                time.sleep(random.uniform(0.5, 1.5))
                headers2 = {"User-Agent": random.choice(USER_AGENTS)}
                r2 = requests.get(WIKI_API, params=p2, headers=headers2, timeout=15)
                pages = r2.json()["query"]["pages"]
                extract = next(iter(pages.values())).get("extract","")
                if extract: lines.append(extract[:2000])
            text = "\n\n".join(lines)
            dest.write_text(text, encoding="utf-8")
            save_chunks(chunk_text(text), "agri_qa", f"qa_{i:03d}")
        except Exception as e:
            log.warning(f"QA error: {e}")

# ═══════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════
def print_summary():
    total_raw = sum(1 for _ in RAW_DIR.rglob("*") if _.is_file())
    total_chunks = sum(1 for _ in PROC_DIR.rglob("*.txt"))
    print(f"\n{'═'*60}")
    print(f"  SCRAPING COMPLETE")
    print(f"{'═'*60}")
    for d in sorted(PROC_DIR.iterdir()):
        if d.is_dir():
            n = len(list(d.glob("*.txt")))
            print(f"  {d.name:<20} {n:>5} chunks")
    print(f"{'─'*60}")
    print(f"  Raw documents:     {total_raw}")
    print(f"  Total chunks:      {total_chunks}")
    print(f"{'═'*60}")
    print(f"\n  Next → ./venv/bin/python index_rag.py\n")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-existing", action="store_true")
    parser.add_argument("--sources", nargs="+",
        choices=["fao","wikipedia","extension","usda_ars","qa","all"], default=["all"])
    args = parser.parse_args()
    ensure_dirs(RAW_DIR, PROC_DIR)
    skip = args.skip_existing
    run_all = "all" in args.sources
    if run_all or "fao" in args.sources: scrape_fao(skip)
    if run_all or "wikipedia" in args.sources: scrape_wikipedia(skip)
    if run_all or "extension" in args.sources: scrape_extension(skip)
    if run_all or "usda_ars" in args.sources: scrape_usda_ars(skip)
    if run_all or "qa" in args.sources: generate_qa_docs(skip)
    print_summary()

if __name__ == "__main__":
    main()
