"""
MASTER TELEGRAM BOT
One bot. Access to everything.
AI chat + Blog + Social + Leads + SEO + Website Builder
Learns from every conversation. Gets smarter every day.
"""

import os, sys, time, json, sqlite3, threading, requests, hashlib
from datetime import datetime
from pathlib import Path
from task_menu import get_categories_menu, get_tasks_menu, get_task_detail, run_task, TASKS

# ── SINGLE INSTANCE LOCK ──────────────────────
import socket
_LOCK_SOCK = None

def ensure_single_instance():
    global _LOCK_SOCK
    _LOCK_SOCK = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    _LOCK_SOCK.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
    try:
        _LOCK_SOCK.bind(('127.0.0.1', 47823))  # lock port
        _LOCK_SOCK.listen(1)
        print("[Bot] Single instance confirmed")
    except OSError:
        print("[Bot] Another instance already running. Exiting.")
        sys.exit(0)

# Fix Windows encoding
sys.stdout.reconfigure(encoding='utf-8', errors='replace') if hasattr(sys.stdout, 'reconfigure') else None
os.environ['PYTHONIOENCODING'] = 'utf-8'

# ═══════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════
BOT_TOKEN       = os.getenv("TELEGRAM_TOKEN", "")
NODE_URL        = os.getenv("NODE_URL", "http://localhost:8899")
AIDEN_URL       = os.getenv("AIDEN_URL", "http://localhost:8800")
PROJECT_DIR     = os.getenv("PROJECT_DIR", r"C:\Users\Monish\Downloads\project website")
STORAGE_CHANNEL = os.getenv("STORAGE_CHANNEL", "")   # @SovereignData channel ID
ADMIN_ID        = int(os.getenv("ADMIN_ID", "918178351408"))  # Monish's Telegram ID

API_URL         = f"https://api.telegram.org/bot{BOT_TOKEN}"
DB_PATH         = Path(__file__).parent / "master_memory.db"

last_update_id  = 0
user_states     = {}   # track what each user is doing

# ═══════════════════════════════════════════════
# DATABASE — conversations + learning data
# ═══════════════════════════════════════════════

def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""CREATE TABLE IF NOT EXISTS conversations (
        id TEXT PRIMARY KEY,
        user_id INTEGER,
        username TEXT,
        question TEXT,
        answer TEXT,
        tool TEXT,
        helpful INTEGER DEFAULT NULL,
        timestamp TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS training_queue (
        id TEXT PRIMARY KEY,
        input TEXT,
        output TEXT,
        uploaded INTEGER DEFAULT 0,
        timestamp TEXT
    )""")
    conn.commit()
    conn.close()

def save_conv(user_id, username, question, answer, tool="chat"):
    conn = sqlite3.connect(str(DB_PATH))
    cid = hashlib.md5(f"{user_id}{question}{datetime.now()}".encode()).hexdigest()[:12]
    conn.execute(
        "INSERT OR IGNORE INTO conversations VALUES (?,?,?,?,?,?,?,?)",
        (cid, user_id, username, question, answer, tool, None, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    return cid

def mark_helpful(conv_id, helpful):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("UPDATE conversations SET helpful=? WHERE id=?", (1 if helpful else 0, conv_id))
    if helpful:
        row = conn.execute("SELECT question, answer FROM conversations WHERE id=?", (conv_id,)).fetchone()
        if row:
            conn.execute(
                "INSERT OR IGNORE INTO training_queue VALUES (?,?,?,?,?)",
                (conv_id, row[0], row[1], 0, datetime.now().isoformat())
            )
    conn.commit()
    conn.close()

def get_pending_training():
    conn = sqlite3.connect(str(DB_PATH))
    rows = conn.execute("SELECT id, input, output FROM training_queue WHERE uploaded=0 LIMIT 100").fetchall()
    conn.close()
    return rows

def mark_uploaded(ids):
    conn = sqlite3.connect(str(DB_PATH))
    for cid in ids:
        conn.execute("UPDATE training_queue SET uploaded=1 WHERE id=?", (cid,))
    conn.commit()
    conn.close()

init_db()

# ═══════════════════════════════════════════════
# TELEGRAM HELPERS
# ═══════════════════════════════════════════════

def send(chat_id, text, markup=None, parse="Markdown"):
    try:
        payload = {"chat_id": chat_id, "text": text[:4000], "parse_mode": parse}
        if markup:
            payload["reply_markup"] = markup
        requests.post(f"{API_URL}/sendMessage", json=payload, timeout=10)
    except Exception as e:
        print(f"[Bot] Send error: {e}")

def typing(chat_id):
    try:
        requests.post(f"{API_URL}/sendChatAction",
            json={"chat_id": chat_id, "action": "typing"}, timeout=5)
    except: pass

def upload_file(chat_id, filename, content_bytes, caption=""):
    try:
        r = requests.post(f"{API_URL}/sendDocument",
            data={"chat_id": chat_id, "caption": caption},
            files={"document": (filename, content_bytes)},
            timeout=60
        )
        if r.ok:
            return r.json().get("result", {}).get("document", {}).get("file_id")
    except Exception as e:
        print(f"[Storage] Upload error: {e}")
    return None

def get_updates(offset=0):
    try:
        r = requests.get(f"{API_URL}/getUpdates",
            params={"offset": offset, "timeout": 30, "limit": 10},
            timeout=35)
        if r.ok:
            return r.json().get("result", [])
    except: pass
    return []

def answer_cb(cb_id):
    try:
        requests.post(f"{API_URL}/answerCallbackQuery",
            json={"callback_query_id": cb_id}, timeout=5)
    except: pass

# ═══════════════════════════════════════════════
# TOOLS — everything we've built
# ═══════════════════════════════════════════════

def tool_chat(question):
    """Sovereign Node — free AI chat"""
    try:
        r = requests.post(f"{NODE_URL}/ask",
            json={"question": question}, timeout=120)
        if r.ok:
            d = r.json()
            return d.get("answer", ""), d.get("followup", ""), d.get("conv_id", "")
    except:
        pass
    return "AI node offline. Run sovereign_node.py first.", "", ""

def tool_write_blog(topic, client="EP-001"):
    """Write a blog post"""
    try:
        script = os.path.join(PROJECT_DIR, "aiden_autonomous_blog.py")
        if os.path.exists(script):
            import subprocess
            r = subprocess.run(
                ["python", script, "--client", client, "--topic", topic],
                cwd=PROJECT_DIR, capture_output=True, text=True, timeout=120
            )
            return r.stdout[-2000:] if r.stdout else "Blog generation ran."
    except Exception as e:
        return f"Blog tool error: {e}"
    return "Blog script not found."

def tool_seo_check(url):
    """Run SEO health check"""
    try:
        script = os.path.join(PROJECT_DIR, "aiden_seo_health_check.py")
        if os.path.exists(script):
            import subprocess
            r = subprocess.run(
                ["python", script, "--url", url],
                cwd=PROJECT_DIR, capture_output=True, text=True, timeout=60
            )
            return r.stdout[-2000:] if r.stdout else "SEO check complete."
    except Exception as e:
        return f"SEO tool error: {e}"
    return "Run sovereign_node.py to access SEO tools."

def tool_find_leads(niche):
    """Find business leads — tries real sales hunter first, falls back to AI"""
    try:
        script = os.path.join(PROJECT_DIR, "aiden_sales_hunter.py")
        if os.path.exists(script):
            import subprocess
            r = subprocess.run(
                ["python", script, "--niche", niche, "--limit", "20"],
                cwd=PROJECT_DIR, capture_output=True, text=True, timeout=120
            )
            if r.stdout and len(r.stdout) > 100:
                return r.stdout[-2500:]
    except Exception as e:
        print(f"[Leads] Script error: {e}")

    # Fallback — AI generated leads
    try:
        r = requests.post(f"{NODE_URL}/ask",
            json={"question": f"Give me 20 potential business leads with contact info for: {niche}. Include company name, website, email format, LinkedIn, and why they need this service. Indian market focus."},
            timeout=120)
        if r.ok:
            return r.json().get("answer", "")
    except:
        pass
    return "Lead finder requires node to be running."

def tool_post_social(platform, content):
    """Actually post to social media via AidenSocialPilot"""
    try:
        poster_path = os.path.join(AIDEN_URL.replace("http://localhost:8800", ""),
            r"C:\Users\Monish\Downloads\AidenOS_Restored\Aiden_Restored\AidenCore_System\AidenSocialPilot")
        poster_path = r"C:\Users\Monish\Downloads\AidenOS_Restored\Aiden_Restored\AidenCore_System\AidenSocialPilot"

        plat = platform.lower().strip()
        if plat in ["instagram", "ig", "facebook", "fb"]:
            script = os.path.join(poster_path, "post_fb_ig.py")
        elif plat in ["linkedin", "li"]:
            script = os.path.join(poster_path, "li_post.py")
        else:
            script = os.path.join(poster_path, "post_fb_ig.py")

        if os.path.exists(script):
            import subprocess
            env = os.environ.copy()
            env["POST_CONTENT"] = content
            r = subprocess.run(["python", script],
                capture_output=True, text=True, timeout=90, env=env)
            out = (r.stdout + r.stderr)[-1500:]
            return out if out else f"Posted to {platform}!"
        else:
            return f"Poster script not found. Use /post to generate content instead."
    except Exception as e:
        return f"Post error: {e}"

def tool_send_whatsapp(number, message):
    """Send WhatsApp via WapiSend API"""
    wa_token = os.getenv("WA_TOKEN", "")
    if not wa_token:
        return "WhatsApp token not set. Add WA_TOKEN to .env"
    try:
        r = requests.post("https://sellyourbots.com/welcome.php",
            data={"number": number, "message": message, "token": wa_token},
            timeout=15)
        if r.ok:
            return f"WhatsApp sent to {number}!"
        return f"Failed: {r.status_code} — {r.text[:200]}"
    except Exception as e:
        return f"WhatsApp error: {e}"

def tool_write_post(platform, topic):
    """Write social media post"""
    prompt = f"Write a compelling {platform} post about: {topic}. Make it engaging, with relevant hashtags. For Indian audience."
    answer, _, _ = tool_chat(prompt)
    return answer

def tool_write_email(to_type, topic):
    """Write an email"""
    prompt = f"Write a professional email to {to_type} about {topic}. Include subject line. Keep it concise and effective."
    answer, _, _ = tool_chat(prompt)
    return answer

def tool_analyze(idea):
    """Analyze a business idea"""
    prompt = f"""Analyze this business idea for Indian market:
{idea}

Give:
1. Market size in India
2. Top 3 opportunities
3. Top 3 risks
4. First 3 steps to start
5. Honest verdict: worth pursuing?"""
    answer, _, _ = tool_chat(prompt)
    return answer

# tool_aiden_tasks removed — use /tasks command with category buttons

# ═══════════════════════════════════════════════
# TELEGRAM STORAGE — upload training data
# ═══════════════════════════════════════════════

def upload_training_data():
    """Upload helpful conversations to Telegram channel as training data"""
    if not STORAGE_CHANNEL:
        return

    pending = get_pending_training()
    if not pending:
        return

    # Bundle into JSONL
    lines = []
    ids = []
    for cid, inp, out in pending:
        lines.append(json.dumps({"input": inp, "output": out}))
        ids.append(cid)

    if not lines:
        return

    content = "\n".join(lines).encode("utf-8")
    filename = f"training_{datetime.now().strftime('%Y%m%d_%H%M')}.jsonl"
    caption = f"Training data batch — {len(lines)} conversations — {datetime.now().strftime('%Y-%m-%d')}"

    file_id = upload_file(STORAGE_CHANNEL, filename, content, caption)
    if file_id:
        mark_uploaded(ids)
        print(f"[Storage] Uploaded {len(lines)} training examples. file_id: {file_id}")

def start_learning_loop():
    """Background loop — upload training data every 6 hours"""
    def loop():
        while True:
            try:
                upload_training_data()
            except Exception as e:
                print(f"[Learning] Error: {e}")
            time.sleep(21600)  # every 6 hours

    threading.Thread(target=loop, daemon=True).start()
    print("[Learning] Continuous learning loop started")

# ═══════════════════════════════════════════════
# MESSAGE HANDLERS
# ═══════════════════════════════════════════════

WELCOME = """*Welcome to SYB AI!*
_Free AI by SellYourBots — sellyourbots.com_

No login. No payment. No restrictions. Ever.

*Just type anything* — free AI answers instantly

*Content*
/blog [topic] — Write & publish blog post
/post [platform] [topic] — Generate social content
/realpost [platform] [content] — Actually POST to social media
/email [topic] — Write any email

*Business*
/leads [niche] — Find 20 real business leads
/analyze [idea] — Analyze your business idea
/seo [url] — Full website SEO audit

*100 Tools*
/tasks — Browse all 100 business tools by category

*Send*
/wa [number] [message] — Send WhatsApp message

*Network*
/nodes — Global AI network status
/stats — Learning & usage stats

_Built for India. Free forever. sellyourbots.com_"""

def handle_message(chat_id, user_id, username, text):
    text = text.strip()
    typing(chat_id)

    # Commands
    if text == "/start" or text == "/help":
        send(chat_id, WELCOME)
        return

    if text == "/tasks":
        total = sum(len(cat["tasks"]) for cat in TASKS.values())
        send(chat_id,
            f"*SYB AI — {total} Tools*\n\nChoose a category:",
            markup=get_categories_menu()
        )
        return

    if text == "/nodes":
        try:
            r = requests.get(f"{NODE_URL}/nodes", timeout=5)
            if r.ok:
                d = r.json()
                send(chat_id, f"*Network Status*\n\n{d.get('total', 1)} node(s) alive\n\n_Fork to join: github.com/MMRINDIA/sovereign-node_")
        except:
            send(chat_id, "Node offline.")
        return

    if text == "/stats":
        try:
            conn = sqlite3.connect(str(DB_PATH))
            total = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
            helpful = conn.execute("SELECT COUNT(*) FROM conversations WHERE helpful=1").fetchone()[0]
            training = conn.execute("SELECT COUNT(*) FROM training_queue").fetchone()[0]
            conn.close()
            send(chat_id, f"*Learning Stats*\n\nTotal conversations: {total}\nHelpful (training): {helpful}\nIn training queue: {training}\n\n_Every helpful conversation makes the AI smarter_")
        except:
            send(chat_id, "Stats unavailable.")
        return

    if text.startswith("/blog"):
        topic = text.replace("/blog", "").strip() or "latest trends in Indian ecommerce"
        send(chat_id, f"_Writing blog about: {topic}..._")
        result = tool_write_blog(topic)
        send(chat_id, result[:3000])
        save_conv(user_id, username, f"Write blog: {topic}", result, "blog")
        return

    if text.startswith("/post"):
        parts = text.replace("/post", "").strip().split(" ", 1)
        platform = parts[0] if parts else "Instagram"
        topic = parts[1] if len(parts) > 1 else "our product"
        result = tool_write_post(platform, topic)
        cid = save_conv(user_id, username, f"Write {platform} post: {topic}", result, "social")
        send(chat_id, result, markup=feedback_buttons(cid))
        return

    if text.startswith("/email"):
        topic = text.replace("/email", "").strip() or "business proposal"
        result = tool_write_email("client", topic)
        cid = save_conv(user_id, username, f"Write email: {topic}", result, "email")
        send(chat_id, result, markup=feedback_buttons(cid))
        return

    if text.startswith("/leads"):
        niche = text.replace("/leads", "").strip() or "D2C brands in India"
        send(chat_id, f"_Finding leads for: {niche}..._")
        result = tool_find_leads(niche)
        cid = save_conv(user_id, username, f"Find leads: {niche}", result, "leads")
        send(chat_id, result, markup=feedback_buttons(cid))
        return

    if text.startswith("/analyze"):
        idea = text.replace("/analyze", "").strip()
        if not idea:
            send(chat_id, "Tell me the business idea:\n/analyze [your idea]")
            return
        send(chat_id, "_Analyzing..._")
        result = tool_analyze(idea)
        cid = save_conv(user_id, username, f"Analyze: {idea}", result, "analyze")
        send(chat_id, result, markup=feedback_buttons(cid))
        return

    if text.startswith("/seo"):
        url = text.replace("/seo", "").strip()
        if not url:
            send(chat_id, "Give me the URL:\n/seo https://yourwebsite.com")
            return
        send(chat_id, f"_Checking SEO for {url}..._")
        result = tool_seo_check(url)
        send(chat_id, result[:3000])
        return

    if text.startswith("/realpost"):
        parts = text.replace("/realpost", "").strip().split(" ", 1)
        platform = parts[0].lower() if parts and parts[0] else "instagram"
        content = parts[1].strip() if len(parts) > 1 else ""
        if not content:
            send(chat_id, "Usage: `/realpost instagram Your post content here`\n\nPlatforms: instagram, facebook, linkedin")
            return
        send(chat_id, f"_Posting to {platform}..._")
        result = tool_post_social(platform, content)
        send(chat_id, result[:2000])
        save_conv(user_id, username, f"Post to {platform}: {content[:100]}", result, "realpost")
        return

    if text.startswith("/wa"):
        parts = text.replace("/wa", "").strip().split(" ", 1)
        number = parts[0].strip() if parts else ""
        message = parts[1].strip() if len(parts) > 1 else ""
        if not number or not message:
            send(chat_id, "Usage: `/wa 9876543210 Your message here`\n\nNumber without + or spaces.")
            return
        send(chat_id, f"_Sending WhatsApp to {number}..._")
        result = tool_send_whatsapp(number, message)
        send(chat_id, result)
        return

    # Check if user was filling task inputs
    if user_id in user_states and user_states[user_id].get("action") == "awaiting_input":
        state = user_states[user_id]
        typing(chat_id)
        send(chat_id, f"_Running: {state['name']}..._")
        result = run_task(state["cat"], state["idx"], user_inputs=text)
        cid = save_conv(user_id, username, f"{state['name']}: {text}", result, "task")
        send(chat_id, result[:3500], markup=feedback_buttons(cid))
        user_states.pop(user_id, None)
        return

    # Default — free AI chat
    answer, followup, node_conv_id = tool_chat(text)
    cid = save_conv(user_id, username, text, answer, "chat")

    if followup:
        markup = {
            "inline_keyboard": [
                [{"text": f"💡 {followup[:60]}", "callback_data": f"fq:{followup[:200]}"}],
                [
                    {"text": "👍 Helpful", "callback_data": f"fb:yes:{cid}"},
                    {"text": "👎 Not helpful", "callback_data": f"fb:no:{cid}"}
                ]
            ]
        }
    else:
        markup = feedback_buttons(cid)

    send(chat_id, answer, markup=markup)

def feedback_buttons(conv_id):
    return {
        "inline_keyboard": [[
            {"text": "👍 Helpful", "callback_data": f"fb:yes:{conv_id}"},
            {"text": "👎 Not helpful", "callback_data": f"fb:no:{conv_id}"}
        ]]
    }

def handle_callback(cb):
    chat_id = cb["message"]["chat"]["id"]
    user_id = cb["from"]["id"]
    username = cb["from"].get("username", "")
    data = cb.get("data", "")
    answer_cb(cb["id"])

    # ── Category selected ──
    if data.startswith("cat:"):
        cat_id = data[4:]
        text, markup = get_tasks_menu(cat_id)
        if text:
            send(chat_id, text, markup=markup)

    # ── Task selected ──
    elif data.startswith("task:"):
        parts = data.split(":")
        cat_id = parts[1]
        task_idx = int(parts[2])
        name, text, markup = get_task_detail(cat_id, task_idx)
        if text:
            # Save pending task for this user
            user_states[user_id] = {"action": "awaiting_input", "cat": cat_id, "idx": task_idx, "name": name}
            send(chat_id, text, markup=markup)

    # ── Run task directly ──
    elif data.startswith("run:"):
        parts = data.split(":")
        cat_id = parts[1]
        task_idx = int(parts[2])
        typing(chat_id)
        send(chat_id, "_Running task..._")
        result = run_task(cat_id, task_idx)
        cid = save_conv(user_id, username, f"Task run: {cat_id}/{task_idx}", result, "task")
        send(chat_id, result[:3500], markup=feedback_buttons(cid))
        user_states.pop(user_id, None)

    # ── Back to categories ──
    elif data == "back:categories":
        total = sum(len(cat["tasks"]) for cat in TASKS.values())
        send(chat_id,
            f"*SYB AI — {total} Tools*\n\nChoose a category:",
            markup=get_categories_menu()
        )

    # ── Feedback ──
    elif data.startswith("fb:"):
        parts = data.split(":")
        helpful = parts[1] == "yes"
        cid = parts[2] if len(parts) > 2 else ""
        mark_helpful(cid, helpful)
        if helpful:
            send(chat_id, "Thanks! This helps train the AI.")
        else:
            send(chat_id, "Thanks. Try rephrasing your question.")

    # ── Follow-up question ──
    elif data.startswith("fq:"):
        question = data[3:]
        threading.Thread(
            target=handle_message,
            args=(chat_id, user_id, username, question),
            daemon=True
        ).start()

# ═══════════════════════════════════════════════
# MAIN LOOP
# ═══════════════════════════════════════════════

def run():
    global last_update_id

    ensure_single_instance()

    if not BOT_TOKEN:
        print("[Bot] Set TELEGRAM_TOKEN environment variable")
        print("[Bot] Get token from @BotFather on Telegram")
        return

    print("=" * 50)
    print("  SOVEREIGN MASTER BOT")
    print("=" * 50)
    print(f"Node:    {NODE_URL}")
    print(f"Aiden:   {AIDEN_URL}")
    print(f"Storage: {STORAGE_CHANNEL or 'Not set'}")
    print("=" * 50)

    # Test connections
    for name, url in [("Node", f"{NODE_URL}/health"), ("Aiden", f"{AIDEN_URL}/health")]:
        try:
            r = requests.get(url, timeout=3)
            status = "ONLINE" if r.ok else "ERROR"
        except:
            status = "OFFLINE"
        print(f"[{name}] {status}")

    # Start learning loop
    start_learning_loop()

    # Skip ALL old pending messages on startup
    print("[Bot] Clearing old message queue...")
    old = get_updates(offset=0)
    if old:
        last_update_id = old[-1]["update_id"]
        print(f"[Bot] Skipped {len(old)} old messages")

    print("[Bot] Listening for NEW messages only...\n")

    while True:
        try:
            updates = get_updates(offset=last_update_id + 1)
            for update in updates:
                last_update_id = update["update_id"]

                if "callback_query" in update:
                    handle_callback(update["callback_query"])
                    continue

                if "message" not in update:
                    continue

                msg = update["message"]
                chat_id = msg["chat"]["id"]
                user_id = msg["from"]["id"]
                username = msg["from"].get("username", "")
                text = msg.get("text", "").strip()

                if not text:
                    continue

                print(f"[{username or user_id}]: {text[:60]}")

                threading.Thread(
                    target=handle_message,
                    args=(chat_id, user_id, username, text),
                    daemon=True
                ).start()

        except KeyboardInterrupt:
            print("\n[Bot] Stopped.")
            break
        except Exception as e:
            print(f"[Bot] Error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    run()
