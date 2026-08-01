"""
telegram_storage.py
Uses Telegram channel as free unlimited storage.
Downloads knowledge. Uploads training data.
160GB free. Forever.
"""

import os, json, requests, gzip, time
from datetime import datetime
from pathlib import Path

BOT_TOKEN       = os.getenv("TELEGRAM_TOKEN", "")
STORAGE_CHANNEL = os.getenv("STORAGE_CHANNEL", "")
API_URL         = f"https://api.telegram.org/bot{BOT_TOKEN}"
CACHE_DIR       = Path(__file__).parent / "knowledge_cache"
CACHE_DIR.mkdir(exist_ok=True)

INDEX_FILE      = CACHE_DIR / "index.json"

# ═══════════════════════════════════════════════
# KNOWLEDGE SOURCES — all free, no login
# ═══════════════════════════════════════════════

KNOWLEDGE_SOURCES = [
    {
        "id": "wiki_india",
        "name": "Wikipedia — India & Business",
        "topics": [
            "India", "Economy_of_India", "Indian_people", "Goods_and_Services_Tax_(India)",
            "Small_and_medium_enterprises_in_India", "E-commerce_in_India",
            "Digital_India", "Startup_India", "Make_in_India",
            "Indian_agriculture", "Reserve_Bank_of_India"
        ],
        "size_mb": 50
    },
    {
        "id": "wiki_tech",
        "name": "Wikipedia — Technology & AI",
        "topics": [
            "Artificial_intelligence", "Machine_learning", "Deep_learning",
            "Python_(programming_language)", "Application_programming_interface",
            "Cloud_computing", "Blockchain", "Cybersecurity"
        ],
        "size_mb": 30
    },
    {
        "id": "wiki_health",
        "name": "Wikipedia — Health & Medicine",
        "topics": [
            "Medicine", "Public_health", "Primary_health_care",
            "Traditional_medicine", "Ayurveda", "Yoga", "Mental_health",
            "Diabetes_mellitus", "Hypertension", "Tuberculosis"
        ],
        "size_mb": 40
    },
    {
        "id": "wiki_law",
        "name": "Wikipedia — Indian Law",
        "topics": [
            "Law_of_India", "Indian_Penal_Code", "Constitution_of_India",
            "Indian_Contract_Act_1872", "Consumer_Protection_Act_2019",
            "Information_Technology_Act_2000", "Companies_Act_2013"
        ],
        "size_mb": 25
    },
    {
        "id": "wiki_business",
        "name": "Wikipedia — Business & Marketing",
        "topics": [
            "Marketing", "Digital_marketing", "Search_engine_optimization",
            "Social_media_marketing", "Content_marketing", "E-commerce",
            "Dropshipping", "Affiliate_marketing", "Entrepreneurship"
        ],
        "size_mb": 35
    }
]

# ═══════════════════════════════════════════════
# DOWNLOAD KNOWLEDGE
# ═══════════════════════════════════════════════

def fetch_wikipedia(topic):
    """Fetch Wikipedia article as text"""
    try:
        r = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic}",
            timeout=10
        )
        if r.ok:
            d = r.json()
            return {
                "title": d.get("title", topic),
                "content": d.get("extract", ""),
                "source": "wikipedia"
            }
    except:
        pass
    return None

def build_knowledge_file(source):
    """Download all articles for a source, save as JSONL"""
    output_path = CACHE_DIR / f"{source['id']}.jsonl"

    print(f"[Storage] Building {source['name']}...")
    articles = []

    for topic in source["topics"]:
        article = fetch_wikipedia(topic)
        if article:
            articles.append(json.dumps(article))
            print(f"  ✓ {topic}")
        time.sleep(0.5)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(articles))

    size_kb = output_path.stat().st_size / 1024
    print(f"[Storage] Saved {len(articles)} articles ({size_kb:.0f}KB) → {output_path.name}")
    return output_path

# ═══════════════════════════════════════════════
# UPLOAD TO TELEGRAM
# ═══════════════════════════════════════════════

def upload_to_telegram(file_path, caption=""):
    """Upload file to Telegram storage channel. Returns file_id."""
    if not BOT_TOKEN or not STORAGE_CHANNEL:
        print("[Storage] No TOKEN or CHANNEL set")
        return None

    try:
        with open(file_path, "rb") as f:
            r = requests.post(
                f"{API_URL}/sendDocument",
                data={"chat_id": STORAGE_CHANNEL, "caption": caption},
                files={"document": (file_path.name, f)},
                timeout=300
            )
        if r.ok:
            file_id = r.json()["result"]["document"]["file_id"]
            print(f"[Storage] Uploaded {file_path.name} → file_id: {file_id[:30]}...")
            return file_id
        else:
            print(f"[Storage] Upload failed: {r.text[:200]}")
    except Exception as e:
        print(f"[Storage] Upload error: {e}")
    return None

def download_from_telegram(file_id, output_path):
    """Download file from Telegram using file_id"""
    try:
        # Get file path
        r = requests.get(f"{API_URL}/getFile", params={"file_id": file_id}, timeout=10)
        if not r.ok:
            return False

        file_path = r.json()["result"]["file_path"]
        download_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}"

        # Download file
        r2 = requests.get(download_url, timeout=300, stream=True)
        if r2.ok:
            with open(output_path, "wb") as f:
                for chunk in r2.iter_content(chunk_size=8192):
                    f.write(chunk)
            print(f"[Storage] Downloaded → {output_path}")
            return True
    except Exception as e:
        print(f"[Storage] Download error: {e}")
    return False

# ═══════════════════════════════════════════════
# INDEX — track what's stored where
# ═══════════════════════════════════════════════

def load_index():
    if INDEX_FILE.exists():
        return json.loads(INDEX_FILE.read_text())
    return {"files": {}, "updated": ""}

def save_index(index):
    INDEX_FILE.write_text(json.dumps(index, indent=2))

def add_to_index(source_id, file_id, filename):
    index = load_index()
    index["files"][source_id] = {
        "file_id": file_id,
        "filename": filename,
        "uploaded": datetime.now().isoformat()
    }
    index["updated"] = datetime.now().isoformat()
    save_index(index)

# ═══════════════════════════════════════════════
# LOAD KNOWLEDGE INTO MEMORY
# ═══════════════════════════════════════════════

def load_all_knowledge():
    """Load all cached knowledge files into memory"""
    knowledge = []
    for jsonl_file in CACHE_DIR.glob("*.jsonl"):
        try:
            with open(jsonl_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        obj = json.loads(line)
                        knowledge.append(obj)
        except Exception as e:
            print(f"[Storage] Load error {jsonl_file}: {e}")

    print(f"[Storage] Loaded {len(knowledge)} knowledge articles from cache")
    return knowledge

# ═══════════════════════════════════════════════
# FULL SETUP — run once to build knowledge base
# ═══════════════════════════════════════════════

def setup_knowledge_base():
    """Download all knowledge, upload to Telegram, save index"""
    print("=" * 50)
    print("  KNOWLEDGE BASE SETUP")
    print("=" * 50)

    index = load_index()

    for source in KNOWLEDGE_SOURCES:
        if source["id"] in index["files"]:
            print(f"[Skip] {source['name']} already uploaded")
            continue

        # Build the file
        file_path = build_knowledge_file(source)

        # Upload to Telegram
        caption = f"{source['name']} | {source['size_mb']}MB | Sovereign Knowledge Base"
        file_id = upload_to_telegram(file_path, caption)

        if file_id:
            add_to_index(source["id"], file_id, file_path.name)
            print(f"[Storage] {source['name']} stored on Telegram forever")
        else:
            print(f"[Storage] {source['name']} saved locally only")

        time.sleep(2)

    print("\n[Storage] Knowledge base ready!")
    print(f"[Storage] {len(index['files'])} sources stored on Telegram")

def upload_training_batch(conversations):
    """Upload a batch of helpful conversations as training data"""
    if not conversations:
        return

    lines = [json.dumps({"input": q, "output": a}) for q, a in conversations]
    content = "\n".join(lines)
    filename = f"training_{datetime.now().strftime('%Y%m%d_%H%M')}.jsonl"
    tmp_path = CACHE_DIR / filename

    tmp_path.write_text(content, encoding="utf-8")
    file_id = upload_to_telegram(tmp_path, f"Training data — {len(lines)} conversations")

    if file_id:
        print(f"[Learning] Uploaded {len(lines)} training examples to Telegram")
        return file_id
    return None

if __name__ == "__main__":
    print("Setting up knowledge base...")
    setup_knowledge_base()

    print("\nLoading knowledge...")
    knowledge = load_all_knowledge()
    print(f"Total articles in memory: {len(knowledge)}")
