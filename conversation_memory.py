"""
conversation_memory.py - Saves conversations locally. Learns patterns.
"""
import json, sqlite3, hashlib
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "memory.db"

def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, question TEXT, answer TEXT, timestamp TEXT, helpful INTEGER DEFAULT NULL, topic TEXT)""")
    conn.commit(); conn.close()

def save_conversation(question, answer, topic="general"):
    conn = sqlite3.connect(str(DB_PATH))
    cid = hashlib.md5(f"{question}{datetime.now()}".encode()).hexdigest()[:12]
    conn.execute("INSERT OR IGNORE INTO conversations VALUES (?,?,?,?,?,?)", (cid, question, answer, datetime.now().isoformat(), None, topic))
    conn.commit(); conn.close()
    return cid

def save_feedback(conv_id, helpful):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("UPDATE conversations SET helpful=? WHERE id=?", (1 if helpful else 0, conv_id))
    conn.commit(); conn.close()

def get_related_context(question, limit=3):
    conn = sqlite3.connect(str(DB_PATH))
    words = [w.lower() for w in question.split() if len(w) > 4]
    if not words: conn.close(); return ""
    results = []
    for word in words[:3]:
        rows = conn.execute("SELECT question, answer FROM conversations WHERE question LIKE ? AND helpful=1 LIMIT 2", (f"%{word}%",)).fetchall()
        results.extend(rows)
    conn.close()
    if not results: return ""
    context = "Based on what helped others:\n"
    seen = set()
    for q, a in results[:limit]:
        if q not in seen:
            context += f"Q: {q[:100]}\nA: {a[:200]}\n---\n"
            seen.add(q)
    return context

def get_suggested_followup(topic):
    FOLLOWUPS = {
        "razorpay": "Most people also need webhook setup after this. Want me to cover that?",
        "payment": "Usually people ask about refunds and error handling next. Need that?",
        "whatsapp": "Most builders also need WhatsApp webhook setup. Want me to explain?",
        "seo": "People usually ask about sitemap and robots.txt next. Need help with those?",
        "shopify": "Most people need product variant setup after this. Want a guide?",
        "instagram": "Usually people need caption templates and hashtag strategy too. Want those?",
        "marketing": "Most people find lead generation is the next bottleneck. Want to tackle that?",
        "website": "People usually need SSL and speed optimization after launch. Need that?",
        "email": "Most builders need email automation sequences next. Want me to write those?",
        "api": "Most developers need rate limiting and error handling next. Need that?",
        "python": "People usually ask about deployment next. Want a deployment guide?",
        "login": "People usually need password reset and session management next. Need those?",
    }
    question_lower = topic.lower()
    for keyword, suggestion in FOLLOWUPS.items():
        if keyword in question_lower:
            return suggestion
    return ""

def get_stats():
    conn = sqlite3.connect(str(DB_PATH))
    total = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    helpful = conn.execute("SELECT COUNT(*) FROM conversations WHERE helpful=1").fetchone()[0]
    topics = conn.execute("SELECT topic, COUNT(*) as c FROM conversations GROUP BY topic ORDER BY c DESC LIMIT 5").fetchall()
    conn.close()
    return {"total_conversations": total, "helpful_count": helpful, "top_topics": [{"topic": t, "count": c} for t, c in topics]}

init_db()