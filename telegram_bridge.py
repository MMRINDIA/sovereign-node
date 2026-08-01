"""
telegram_bridge.py
Connects Telegram to the Sovereign Node.
Anyone with Telegram gets free AI — no download, no setup.
"""

import os
import time
import requests
import threading
from datetime import datetime

# ═══════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════
BOT_TOKEN  = os.getenv("TELEGRAM_TOKEN", "")
NODE_URL   = os.getenv("NODE_URL", "http://localhost:8899")
API_URL    = f"https://api.telegram.org/bot{BOT_TOKEN}"

# Track last update to avoid repeats
last_update_id = 0

# User sessions — remember context per user
user_sessions = {}

# ═══════════════════════════════════════
# TELEGRAM API HELPERS
# ═══════════════════════════════════════

def send_message(chat_id: int, text: str, reply_markup=None):
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        requests.post(f"{API_URL}/sendMessage", json=payload, timeout=10)
    except Exception as e:
        print(f"[Telegram] Send failed: {e}")

def send_typing(chat_id: int):
    try:
        requests.post(f"{API_URL}/sendChatAction",
            json={"chat_id": chat_id, "action": "typing"},
            timeout=5
        )
    except:
        pass

def get_updates(offset: int = 0):
    try:
        r = requests.get(f"{API_URL}/getUpdates",
            params={"offset": offset, "timeout": 30, "limit": 10},
            timeout=35
        )
        if r.ok:
            return r.json().get("result", [])
    except:
        pass
    return []

def answer_callback(callback_id: str):
    try:
        requests.post(f"{API_URL}/answerCallbackQuery",
            json={"callback_query_id": callback_id},
            timeout=5
        )
    except:
        pass

# ═══════════════════════════════════════
# NODE CONNECTOR
# ═══════════════════════════════════════

def ask_node(question: str, user_id: int) -> dict:
    """Send question to sovereign node, get answer + followup."""
    try:
        r = requests.post(f"{NODE_URL}/ask",
            json={"question": question},
            timeout=120
        )
        if r.ok:
            return r.json()
    except Exception as e:
        return {"answer": f"Node offline. Make sure sovereign_node.py is running.\nError: {e}", "followup": ""}
    return {"answer": "No response from node.", "followup": ""}

# ═══════════════════════════════════════
# MESSAGE HANDLERS
# ═══════════════════════════════════════

def handle_start(chat_id: int, first_name: str):
    msg = f"""*Welcome {first_name}!*

I am a free sovereign AI — no login, no payment, no restrictions.

Ask me anything:
• Science, math, physics
• Business, marketing, strategy
• Code, programming, tech
• Medicine, health info
• Law, compliance
• Anything else

Just type your question.

_Powered by Sovereign Node — github.com/MMRINDIA/sovereign-node_"""
    send_message(chat_id, msg)

def handle_stats(chat_id: int):
    try:
        r = requests.get(f"{NODE_URL}/memory/stats", timeout=5)
        if r.ok:
            s = r.json()
            msg = f"""*Node Stats*

Conversations: {s.get('total_conversations', 0)}
Helpful answers: {s.get('helpful_count', 0)}

*Top topics people ask about:*
"""
            for t in s.get('top_topics', []):
                msg += f"• {t['topic']} ({t['count']} times)\n"
            send_message(chat_id, msg)
    except:
        send_message(chat_id, "Stats unavailable — node might be offline.")

def handle_nodes(chat_id: int):
    try:
        r = requests.get(f"{NODE_URL}/nodes", timeout=5)
        if r.ok:
            d = r.json()
            peers = d.get('peers', [])
            total = d.get('total', 1)
            msg = f"*Network Status*\n\n{total} node(s) alive worldwide\n"
            if peers:
                msg += "\nConnected peers:\n"
                for p in peers[:5]:
                    msg += f"• {p.get('id', 'unknown')}\n"
            else:
                msg += "\nSolo node — no peers yet.\n_Be the second node: github.com/MMRINDIA/sovereign-node_"
            send_message(chat_id, msg)
    except:
        send_message(chat_id, "Network info unavailable.")

def handle_question(chat_id: int, user_id: int, question: str):
    # Show typing
    send_typing(chat_id)

    # Get answer from node
    result = ask_node(question, user_id)
    answer = result.get("answer", "No answer")
    followup = result.get("followup", "")
    conv_id = result.get("conv_id", "")

    # Send answer
    send_message(chat_id, answer)

    # Send follow-up suggestion as inline button if available
    if followup:
        keyboard = {
            "inline_keyboard": [[
                {"text": f"💡 {followup[:50]}...", "callback_data": f"followup:{followup}:{conv_id}"}
            ], [
                {"text": "👍 Helpful", "callback_data": f"fb:yes:{conv_id}"},
                {"text": "👎 Not helpful", "callback_data": f"fb:no:{conv_id}"}
            ]]
        }
        send_message(chat_id, "Was this helpful?", reply_markup=keyboard)
    else:
        # Just feedback buttons
        if conv_id:
            keyboard = {
                "inline_keyboard": [[
                    {"text": "👍 Helpful", "callback_data": f"fb:yes:{conv_id}"},
                    {"text": "👎 Not helpful", "callback_data": f"fb:no:{conv_id}"}
                ]]
            }
            send_message(chat_id, "_Rate this answer:_", reply_markup=keyboard)

def handle_callback(callback):
    """Handle button taps."""
    chat_id = callback["message"]["chat"]["id"]
    user_id = callback["from"]["id"]
    data = callback.get("data", "")
    cb_id = callback["id"]

    answer_callback(cb_id)

    if data.startswith("followup:"):
        parts = data.split(":", 2)
        followup_q = parts[1] if len(parts) > 1 else ""
        if followup_q:
            send_message(chat_id, f"_{followup_q}_")
            handle_question(chat_id, user_id, followup_q)

    elif data.startswith("fb:"):
        parts = data.split(":")
        helpful = parts[1] == "yes"
        conv_id = parts[2] if len(parts) > 2 else ""
        if conv_id:
            try:
                requests.post(f"{NODE_URL}/feedback",
                    json={"conv_id": conv_id, "helpful": helpful},
                    timeout=5
                )
            except:
                pass
        send_message(chat_id, "Thanks for the feedback!" if helpful else "Sorry it wasn't helpful. Try rephrasing?")

# ═══════════════════════════════════════
# MAIN LOOP
# ═══════════════════════════════════════

def run():
    global last_update_id

    if not BOT_TOKEN:
        print("[Telegram] No BOT_TOKEN set.")
        print("[Telegram] Get token from @BotFather on Telegram")
        print("[Telegram] Then run: set TELEGRAM_TOKEN=your_token")
        return

    print(f"[Telegram] Bot starting...")
    print(f"[Telegram] Connected to node at {NODE_URL}")

    # Test node connection
    try:
        r = requests.get(f"{NODE_URL}/health", timeout=5)
        if r.ok:
            print(f"[Telegram] Node connected: {r.json().get('node', 'unknown')}")
        else:
            print("[Telegram] WARNING: Node not responding. Start sovereign_node.py first.")
    except:
        print("[Telegram] WARNING: Node offline. Start sovereign_node.py first.")

    print("[Telegram] Listening for messages...")

    while True:
        try:
            updates = get_updates(offset=last_update_id + 1)

            for update in updates:
                last_update_id = update["update_id"]

                # Handle callback queries (button taps)
                if "callback_query" in update:
                    handle_callback(update["callback_query"])
                    continue

                # Handle messages
                if "message" not in update:
                    continue

                msg = update["message"]
                chat_id = msg["chat"]["id"]
                user_id = msg["from"]["id"]
                first_name = msg["from"].get("first_name", "there")
                text = msg.get("text", "").strip()

                if not text:
                    continue

                # Commands
                if text == "/start":
                    handle_start(chat_id, first_name)
                elif text == "/stats":
                    handle_stats(chat_id)
                elif text == "/nodes":
                    handle_nodes(chat_id)
                elif text == "/help":
                    send_message(chat_id,
                        "*Commands:*\n/start — Welcome\n/stats — What people ask\n/nodes — Network status\n\nJust type any question to get an answer."
                    )
                else:
                    # Regular question
                    threading.Thread(
                        target=handle_question,
                        args=(chat_id, user_id, text),
                        daemon=True
                    ).start()

        except KeyboardInterrupt:
            print("[Telegram] Stopped.")
            break
        except Exception as e:
            print(f"[Telegram] Error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    run()
