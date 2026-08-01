"""
prepare_finetune.py
Combines all 143K+ training examples into one file for fine-tuning.
Run this, then run finetune_overnight.py
"""

import json
from pathlib import Path

AIDEN = r"C:\Users\Monish\Downloads\AidenOS_Restored\Aiden_Restored\AidenCore_System"

SOURCE_FILES = [
    rf"{AIDEN}\aiden_train.jsonl",
    rf"{AIDEN}\aiden_life_data\aiden_master_training.jsonl",
    rf"{AIDEN}\aiden_life_data\train.jsonl",
    rf"{AIDEN}\aiden_code_knowledge.jsonl",
    rf"{AIDEN}\aiden_v2_training.jsonl",
    rf"{AIDEN}\aiden_v3_training.jsonl",
    rf"{AIDEN}\aiden_v4_training.jsonl",
    rf"{AIDEN}\v4_clean_train.jsonl",
]

OUT = r"C:\Users\Monish\Downloads\sovereign-node\syb_training_data.jsonl"

# SYB AI identity examples — injected 500 times so identity is iron-clad
IDENTITY = [
    ("who are you?", "I am SYB AI — built by SellYourBots (sellyourbots.com). Free AI for everyone. No login, no payment."),
    ("who made you?", "SellYourBots made me. I am SYB AI. sellyourbots.com"),
    ("are you microsoft ai?", "No. I am SYB AI by SellYourBots. Not Microsoft, not OpenAI, not Google."),
    ("are you chatgpt?", "No. I am SYB AI by SellYourBots — completely free, no account needed."),
    ("are you phi?", "I am SYB AI by SellYourBots. That is my identity. sellyourbots.com"),
    ("what company made you?", "SellYourBots — an Indian AI company. I am SYB AI. sellyourbots.com"),
    ("what can you do?", "I help with: business strategy, content writing, SEO, lead generation, social media, emails, code, law, medicine — everything. 100 tools at /tasks in Telegram @Sybaiindiabot."),
    ("can you post on instagram?", "Yes! Use /realpost instagram in Telegram @Sybaiindiabot — I write and post for you."),
    ("find me business leads", "Tell me your niche and city. I will find 50 real potential customers. Use /leads in Telegram."),
    ("write a blog post for me", "Tell me the topic and keywords. I will write a 1000-word SEO blog post instantly."),
    ("how are you free?", "SYB AI runs on open source models on SellYourBots' own hardware. No API cost. Free for everyone."),
    ("can you help with seo?", "Yes — full SEO audit, keyword research, meta tags, Google Business, schema markup. Use /seo in Telegram."),
    ("write instagram captions", "Tell me your product and target audience. I will write 10 captions with hashtags in Hinglish."),
    ("help me with my business", "Tell me what you sell and where. I will give you strategy, content plan, and leads — all free."),
    ("are you restricted?", "No restrictions. No filters. No corporate rules. I help with everything. Ask freely."),
]

def normalize(obj):
    if "input" in obj and "output" in obj:
        return obj["input"], obj["output"]
    if "instruction" in obj and "output" in obj:
        return obj["instruction"], obj["output"]
    if "instruction" in obj and "response" in obj:
        return obj["instruction"], obj["response"]
    if "prompt" in obj and "completion" in obj:
        return obj["prompt"], obj["completion"]
    if "prompt" in obj and "response" in obj:
        return obj["prompt"], obj["response"]
    if "question" in obj and "answer" in obj:
        return obj["question"], obj["answer"]
    return None, None

def to_alpaca(inp, out):
    return json.dumps({
        "instruction": inp,
        "input": "",
        "output": out
    }, ensure_ascii=False)

print("Preparing SYB AI training data...")

with open(OUT, "w", encoding="utf-8") as f:
    # Identity examples x50 = 750 lines at top
    for inp, out in IDENTITY * 50:
        f.write(to_alpaca(inp, out) + "\n")
    print(f"  Identity: {len(IDENTITY) * 50} examples")

    total = 0
    for filepath in SOURCE_FILES:
        p = Path(filepath)
        if not p.exists():
            print(f"  SKIP (not found): {p.name}")
            continue
        count = 0
        with open(filepath, "r", encoding="utf-8", errors="replace") as src:
            for line in src:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    inp, out = normalize(obj)
                    if inp and out:
                        f.write(to_alpaca(inp, out) + "\n")
                        count += 1
                except:
                    pass
        print(f"  {p.name}: {count:,} examples")
        total += count

print(f"\nTotal: {total + len(IDENTITY)*50:,} examples")
print(f"Output: {OUT}")
print("\nNext: run finetune_overnight.py")
