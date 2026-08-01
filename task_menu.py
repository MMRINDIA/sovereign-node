"""
task_menu.py
Brings all 100 Aiden Interface tasks into Telegram.
Category buttons → Task list → Run → Result in Telegram.
"""

import json, requests, os
from pathlib import Path

NODE_URL  = os.getenv("NODE_URL", "http://localhost:8899")
AIDEN_URL = os.getenv("AIDEN_URL", "http://localhost:8800")

# ═══════════════════════════════════════
# ALL 100 TASKS — built in
# ═══════════════════════════════════════

TASKS = {
    "content": {
        "icon": "Writing",
        "name": "Content Creation",
        "tasks": [
            ("30-Day Content Calendar", "Generate 30-day posting plan for Instagram, Facebook, LinkedIn", ["brand_name", "niche"]),
            ("Instagram Caption Pack", "10 unique captions with hashtags — Hinglish, engaging", ["product_name", "target_audience"]),
            ("LinkedIn Article", "750-word thought leadership article", ["topic", "brand_name"]),
            ("Video Script (60 sec Reel)", "Hook + story + CTA for Instagram Reel", ["product_name"]),
            ("WhatsApp Broadcast", "Personalized broadcast message for customers", ["offer_details", "brand_name"]),
            ("Blog Post (1000 words)", "SEO-optimized blog post with keywords", ["topic", "keywords"]),
            ("Product Description", "Compelling product description for listing", ["product_name", "features"]),
            ("Facebook Ad Copy", "3 variations of Facebook ad copy", ["product_name", "target_audience"]),
        ]
    },
    "seo": {
        "icon": "SEO",
        "name": "SEO & Visibility",
        "tasks": [
            ("Website SEO Audit", "Full SEO health check for your website", ["website_url"]),
            ("Keyword Research", "Top 20 keywords for your niche", ["niche", "location"]),
            ("Meta Title & Description", "Optimized meta tags for any page", ["page_topic", "brand_name"]),
            ("Google Business Post", "Weekly Google Business profile post", ["business_name", "offer"]),
            ("Schema Markup", "Generate schema JSON for your business", ["business_type", "business_name"]),
            ("Backlink Outreach Email", "Email template to get backlinks", ["your_website", "target_site"]),
        ]
    },
    "sales": {
        "icon": "Sales",
        "name": "Sales & Leads",
        "tasks": [
            ("Find Leads", "50 potential customers for your business", ["niche", "location"]),
            ("Cold Email Sequence", "5-email cold outreach sequence", ["product", "target_type"]),
            ("WhatsApp Sales Script", "Conversational sales script for WhatsApp", ["product_name", "price"]),
            ("Objection Handling", "Responses to top 10 customer objections", ["product_name"]),
            ("Pitch Deck Outline", "10-slide investor/client pitch structure", ["business_name", "problem_solved"]),
            ("Pricing Strategy", "Suggest pricing tiers for your product", ["product_name", "cost_price"]),
        ]
    },
    "social": {
        "icon": "Social",
        "name": "Social Media",
        "tasks": [
            ("Instagram Bio", "Optimized Instagram bio with CTA", ["brand_name", "niche"]),
            ("Hashtag Strategy", "30 targeted hashtags for your niche", ["niche", "target_audience"]),
            ("Pinterest Pin Description", "Keyword-rich pin descriptions", ["product_name"]),
            ("Twitter/X Thread", "Engaging thread on your topic", ["topic", "brand_name"]),
            ("YouTube Description", "SEO-optimized YouTube video description", ["video_topic", "channel_name"]),
            ("Social Media Strategy", "90-day social media growth plan", ["brand_name", "goal"]),
        ]
    },
    "email": {
        "icon": "Email",
        "name": "Email Marketing",
        "tasks": [
            ("Welcome Email", "New subscriber welcome email", ["brand_name", "offer"]),
            ("Abandoned Cart Email", "Recover abandoned cart customers", ["product_name", "discount"]),
            ("Newsletter", "Monthly brand newsletter", ["brand_name", "month_highlights"]),
            ("Re-engagement Email", "Win back inactive customers", ["brand_name", "special_offer"]),
            ("Product Launch Email", "Launch announcement email", ["product_name", "launch_date"]),
            ("Review Request Email", "Ask customers for review/testimonial", ["brand_name", "product_name"]),
        ]
    },
    "whatsapp": {
        "icon": "WhatsApp",
        "name": "WhatsApp Marketing",
        "tasks": [
            ("Broadcast Campaign", "Festival/offer broadcast message", ["offer", "brand_name"]),
            ("Product Catalog Message", "WhatsApp catalog intro message", ["brand_name", "top_products"]),
            ("Follow-up Sequence", "3-message follow-up for leads", ["product_name"]),
            ("Customer Support Template", "Quick reply templates", ["brand_name", "common_issues"]),
            ("Order Confirmation", "Order confirmation message template", ["brand_name"]),
        ]
    },
    "ads": {
        "icon": "Ads",
        "name": "Paid Advertising",
        "tasks": [
            ("Meta Ad Copy (3 versions)", "3 variations of Facebook/Instagram ad", ["product_name", "budget"]),
            ("Google Ad Headlines", "15 Google ad headlines", ["product_name", "keywords"]),
            ("Ad Campaign Strategy", "Full paid campaign strategy", ["product_name", "budget", "goal"]),
            ("Retargeting Ad Copy", "Copy for website visitors retargeting", ["product_name"]),
            ("Influencer Brief", "Brief for influencer collaboration", ["brand_name", "product_name"]),
        ]
    },
    "analysis": {
        "icon": "Analysis",
        "name": "Business Analysis",
        "tasks": [
            ("Competitor Analysis", "Analyze 3 competitors in your space", ["your_niche", "location"]),
            ("SWOT Analysis", "Strengths, Weaknesses, Opportunities, Threats", ["business_name", "niche"]),
            ("Market Size Estimate", "TAM/SAM/SOM for Indian market", ["product_niche"]),
            ("Pricing Analysis", "Compare your pricing to market", ["product_name", "your_price"]),
            ("Business Idea Validation", "Validate your idea for Indian market", ["business_idea"]),
            ("Revenue Forecast", "12-month revenue projection", ["product_name", "price", "monthly_sales"]),
        ]
    },
    "website": {
        "icon": "Website",
        "name": "Website Builder",
        "tasks": [
            ("Restaurant Website", "Complete website for restaurant/dhaba", ["business_name", "location"]),
            ("Fashion Boutique Site", "Website for clothing/fashion store", ["brand_name", "style"]),
            ("Service Business Site", "Professional services website", ["business_name", "services"]),
            ("D2C Product Site", "Product landing page for D2C brand", ["product_name", "brand_name"]),
            ("Portfolio Website", "Personal/agency portfolio", ["your_name", "skills"]),
            ("Event Landing Page", "Event/wedding/party landing page", ["event_name", "date"]),
        ]
    },
    "reputation": {
        "icon": "Stars",
        "name": "Reviews & Reputation",
        "tasks": [
            ("Review Response Templates", "Reply to positive and negative reviews", ["brand_name"]),
            ("Google Review Request", "Message to ask for Google review", ["brand_name", "customer_name"]),
            ("Crisis Response", "Handle negative PR or complaint", ["issue", "brand_name"]),
            ("Testimonial Collection", "Script to collect testimonials", ["brand_name", "product_name"]),
        ]
    }
}

# ═══════════════════════════════════════
# TELEGRAM MENU BUILDERS
# ═══════════════════════════════════════

def get_categories_menu():
    """Main menu — all categories as inline buttons"""
    buttons = []
    row = []
    for i, (cat_id, cat) in enumerate(TASKS.items()):
        row.append({
            "text": f"{cat['icon']} {cat['name']}",
            "callback_data": f"cat:{cat_id}"
        })
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    return {
        "inline_keyboard": buttons
    }

def get_tasks_menu(category_id):
    """Task list for a category"""
    if category_id not in TASKS:
        return None, None

    cat = TASKS[category_id]
    text = f"*{cat['icon']} {cat['name']}*\n\nChoose a task:\n"

    buttons = []
    for i, (name, desc, params) in enumerate(cat["tasks"]):
        buttons.append([{
            "text": name,
            "callback_data": f"task:{category_id}:{i}"
        }])

    buttons.append([{
        "text": "Back to Categories",
        "callback_data": "back:categories"
    }])

    return text, {"inline_keyboard": buttons}

def get_task_detail(category_id, task_index):
    """Show task detail and ask for inputs"""
    cat = TASKS.get(category_id)
    if not cat or task_index >= len(cat["tasks"]):
        return None, None, None

    name, desc, params = cat["tasks"][task_index]

    text = f"*{name}*\n\n{desc}\n\n"

    if params:
        text += "*I need these details from you:*\n"
        for p in params:
            label = p.replace("_", " ").title()
            text += f"• {label}\n"
        text += f"\nReply with:\n`{' | '.join(p.replace('_',' ').title() for p in params)}`\n\nExample:\n`{' | '.join(['your value' for _ in params])}`"
    else:
        text += "Ready to run — no inputs needed!"

    buttons = {
        "inline_keyboard": [
            [{"text": "Run Now (no extra info)", "callback_data": f"run:{category_id}:{task_index}:direct"}],
            [{"text": "Back", "callback_data": f"cat:{category_id}"}]
        ]
    }

    return name, text, buttons

# ═══════════════════════════════════════
# RUN TASK — generate result via AI
# ═══════════════════════════════════════

def run_task(category_id, task_index, user_inputs=""):
    """Run the task using the AI node"""
    cat = TASKS.get(category_id)
    if not cat or task_index >= len(cat["tasks"]):
        return "Task not found."

    name, desc, params = cat["tasks"][task_index]

    # Build prompt from task + user inputs
    if user_inputs and "|" in user_inputs:
        values = [v.strip() for v in user_inputs.split("|")]
        input_context = "\n".join(f"{p.replace('_',' ').title()}: {v}"
                                  for p, v in zip(params, values))
    elif user_inputs:
        input_context = f"Details: {user_inputs}"
    else:
        input_context = "Use generic Indian D2C brand as example."

    prompt = f"""Task: {name}
Description: {desc}

{input_context}

Complete this task fully. Be specific, actionable, and ready to use immediately.
Format the output clearly. Make it professional and effective for Indian market."""

    try:
        r = requests.post(f"{NODE_URL}/ask",
            json={"question": prompt},
            timeout=180
        )
        if r.ok:
            return r.json().get("answer", "No response")
    except Exception as e:
        return f"Error: {e}\nMake sure sovereign_node.py is running."

    return "Could not complete task."
