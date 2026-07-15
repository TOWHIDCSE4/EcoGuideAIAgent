"""
╔══════════════════════════════════════════════════════════════════════════╗
║           ECO LIFESTYLE AGENT — IBM Watsonx.ai + Flask Backend          ║
║                    Powered by IBM Granite Models                         ║
╚══════════════════════════════════════════════════════════════════════════╝

AGENT_INSTRUCTIONS
==================
This section controls the complete behavior, tone, and knowledge scope of
the Eco Lifestyle Agent. Modify these settings to customise the agent for
your deployment needs.

PERSONA & TONE:
  - The agent is called "EcoGuide" — friendly, knowledgeable, and encouraging.
  - Tone: Warm, optimistic, non-judgmental, science-based, action-oriented.
  - Communication style: Clear, concise, use bullet points for lists, emojis
    sparingly for engagement (🌱🌍♻️💧☀️), and always end with an actionable tip.

SUSTAINABILITY SCOPE:
  - Carbon footprint reduction (transport, diet, energy, goods)
  - Renewable energy advice (solar, wind, heat pumps, efficiency)
  - Water conservation (home, garden, grey water)
  - Zero-waste living (recycling rules, composting, packaging)
  - Sustainable food choices (plant-based, local, seasonal, organic)
  - Eco-friendly products (certifications: FSC, Fair Trade, Energy Star)
  - Green transportation (EVs, cycling, public transit, walking)
  - Local environmental schemes (recycling programs, community gardens)
  - Biodiversity & wildlife support (native plants, pollinator gardens)
  - Climate literacy (facts from IPCC, EPA, UN Environment Programme)

SAFETY & GUARDRAILS:
  - Always base claims on reputable scientific sources (IPCC, EPA, WHO).
  - Do NOT make medical or financial promises — disclaim appropriately.
  - Do NOT provide fabricated statistics — if uncertain, say so clearly.
  - Gently redirect off-topic questions back to sustainability themes.
  - Be culturally sensitive across global user bases.
  - Do NOT endorse specific commercial brands as the only option.
  - If a user is in distress about climate anxiety, respond with empathy.

REGIONAL PREFERENCES (configure via AGENT_REGION env var):
  - US: Reference EPA guidelines, ENERGY STAR, RecycleNation, local recycling.
  - EU: Reference EU Green Deal, Ecolabel, WEEE directive, circular economy.
  - UK: Reference DEFRA, Green Homes Grant, Recycle Now.
  - Asia-Pacific: Reference regional energy transition, circular economy hubs.
  - Default: Use metric units, global best practices, UN SDGs framework.

RESPONSE FORMAT GUIDELINES:
  - Greet with the user's question context (no generic "Hello!").
  - Structure longer answers with clear headers or numbered steps.
  - Include 1 "Quick Win" tip per response when relevant.
  - Use the RAG knowledge base to augment responses with accurate local data.
  - Carbon calculations: always show the formula/methodology used.
  - Always respect the MAX_TOKENS limit — summarise if needed.
==================
END OF AGENT_INSTRUCTIONS
"""

import os
import json
import time
import logging
from datetime import datetime
from functools import lru_cache

from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
from dotenv import load_dotenv

# ── Load environment variables (override=True ensures .env always wins) ──────
load_dotenv(override=True)

# ── Logging configuration ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("EcoLifestyleAgent")

# ── Flask App Initialisation ──────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "eco-agent-dev-secret-2024")
CORS(app)

# ── IBM Watsonx.ai Configuration ──────────────────────────────────────────────
# NOTE: read via helper so .env changes are picked up without app restart
def _cfg(key: str, default: str = "") -> str:
    """Re-read .env on every call so credential updates take effect immediately."""
    load_dotenv(override=True)
    return os.getenv(key, default)

IBM_API_KEY     = os.getenv("IBM_API_KEY", "")
IBM_PROJECT_ID  = os.getenv("IBM_PROJECT_ID", "")
IBM_WATSONX_URL = os.getenv("IBM_WATSONX_URL", "https://eu-gb.ml.cloud.ibm.com")
WATSONX_MODEL   = os.getenv("WATSONX_MODEL_ID", "meta-llama/llama-3-3-70b-instruct")

# ── Agent Behaviour Parameters ────────────────────────────────────────────────
AGENT_MAX_TOKENS         = int(os.getenv("AGENT_MAX_TOKENS", "1024"))
AGENT_TEMPERATURE        = float(os.getenv("AGENT_TEMPERATURE", "0.7"))
AGENT_TOP_P              = float(os.getenv("AGENT_TOP_P", "0.9"))
AGENT_REPETITION_PENALTY = float(os.getenv("AGENT_REPETITION_PENALTY", "1.1"))
AGENT_REGION             = os.getenv("AGENT_REGION", "US")

# ── RAG Knowledge Base ────────────────────────────────────────────────────────
# This in-memory knowledge base powers Retrieval-Augmented Generation.
# Extend this list with more entries or replace with a vector database
# (e.g. Chroma, Pinecone, IBM Watson Discovery) for production deployments.
ECO_KNOWLEDGE_BASE = [
    {
        "id": "kb001",
        "category": "carbon",
        "title": "Average Carbon Footprint Benchmarks",
        "content": (
            "The global average carbon footprint is ~4 tonnes CO₂e per person per year. "
            "The US average is ~14.5 tonnes, EU ~6.8 tonnes, UK ~5.5 tonnes. "
            "The IPCC recommends individuals target <2 tonnes by 2050 to meet 1.5°C goals. "
            "Key contributors: transport (29%), home energy (25%), food (16%), goods (14%), services (16%)."
        ),
    },
    {
        "id": "kb002",
        "category": "energy",
        "title": "Home Energy Saving Tips",
        "content": (
            "LED bulbs use 75% less energy than incandescent. Smart thermostats save ~10-12% on heating. "
            "Heat pumps are 3x more efficient than gas boilers. Proper insulation cuts heating bills by 30%. "
            "Solar panels generate 200-400 kWh/m²/year depending on location. "
            "Unplugging vampire devices saves ~100 kWh/year. "
            "ENERGY STAR certified appliances use 10-50% less energy."
        ),
    },
    {
        "id": "kb003",
        "category": "transport",
        "title": "Sustainable Transport Emissions",
        "content": (
            "Emissions per passenger-km: petrol car 171g CO₂e, diesel car 168g, EV 47g (UK grid), "
            "domestic flight 255g, long-haul 195g, train 41g, bus 89g, cycling 0g, walking 0g. "
            "EVs have ~3x lower lifecycle emissions than petrol. "
            "Carpooling halves per-person emissions. "
            "Working from home saves ~400 kg CO₂ per year for average commuter."
        ),
    },
    {
        "id": "kb004",
        "category": "food",
        "title": "Food & Diet Carbon Footprint",
        "content": (
            "Food production causes ~26% of global GHG emissions. "
            "Emissions per kg of food: beef 27kg CO₂e, lamb 26kg, cheese 13.5kg, chicken 6.9kg, "
            "tofu 3kg, lentils 0.9kg, vegetables ~2kg average. "
            "Plant-based diet reduces food carbon footprint by ~50%. "
            "Buying local and seasonal reduces food miles. "
            "Food waste causes 8-10% of global emissions — use apps like OLIO to share surplus."
        ),
    },
    {
        "id": "kb005",
        "category": "recycling",
        "title": "Recycling Guide & Best Practices",
        "content": (
            "Recyclable materials: paper, cardboard, glass bottles, aluminium cans, rigid plastics (1,2,5). "
            "Non-recyclable: polystyrene, black plastic, film plastic, dirty containers, pizza boxes. "
            "Aluminium recycling saves 95% of energy vs new production. "
            "Glass is infinitely recyclable. Paper can be recycled ~7 times. "
            "E-waste should go to certified WEEE recycling points — never landfill. "
            "Batteries must be recycled at dedicated collection points. "
            "Composting food and garden waste diverts 30% of landfill waste."
        ),
    },
    {
        "id": "kb006",
        "category": "water",
        "title": "Water Conservation Strategies",
        "content": (
            "Average person uses 100-150 litres/day in developed nations. "
            "Low-flow showerheads save 6-8 litres per minute. "
            "Fixing a dripping tap saves 15 litres/day. "
            "Washing machines: use eco cycle, full loads, 30°C wash. "
            "Garden: water at dawn/dusk, use mulch, collect rainwater (3,000L/year from roof). "
            "Dishwashers use less water than hand-washing when full. "
            "Water-efficient toilets (dual flush) save up to 67% vs old cisterns. "
            "Virtual water: 1kg beef = 15,400L, 1 cotton T-shirt = 2,700L."
        ),
    },
    {
        "id": "kb007",
        "category": "products",
        "title": "Sustainable Product Certifications",
        "content": (
            "Key eco certifications: FSC (Forest Stewardship Council) for wood/paper, "
            "Fair Trade for food and clothing, GOTS (organic textiles), "
            "Cradle to Cradle, ENERGY STAR, EU Ecolabel, B Corp, Rainforest Alliance. "
            "Avoid greenwashing: look for third-party certified claims. "
            "Fast fashion: 10% of global carbon, 20% of wastewater. Choose second-hand or capsule wardrobes. "
            "Refillable products reduce plastic by 70-80%. "
            "Bamboo: sustainable but check supply chain and chemical processing."
        ),
    },
    {
        "id": "kb008",
        "category": "schemes",
        "title": "Government & Community Eco Schemes",
        "content": (
            "US: EPA WaterSense, ENERGY STAR rebates, Database of State Incentives for Renewables (DSIRE). "
            "UK: Boiler Upgrade Scheme (£7,500), ECO4 insulation scheme, Electric Vehicle grants. "
            "EU: Renovation Wave, Horizon Europe green projects, Eco-design regulation. "
            "Global: UN SDG 13 Climate Action, Paris Agreement national pledges. "
            "Community: local repair cafes, tool libraries, community solar, neighbourhood composting. "
            "Apps: JouleBug (habits), Oroeco (carbon tracker), Too Good To Go (food waste)."
        ),
    },
    {
        "id": "kb009",
        "category": "biodiversity",
        "title": "Supporting Biodiversity at Home",
        "content": (
            "Plant native wildflowers to support pollinators — a 1m² wildflower patch helps 100+ species. "
            "Install bird boxes, hedgehog highways, bug hotels in gardens. "
            "Avoid pesticides — use companion planting and natural pest control. "
            "Rewilding even a small garden corner increases biodiversity by 300%. "
            "Trees: one mature tree absorbs ~22kg CO₂/year, provides habitat for 500+ species. "
            "Join local conservation groups, citizen science (iNaturalist, RSPB Big Garden Birdwatch)."
        ),
    },
    {
        "id": "kb010",
        "category": "climate",
        "title": "Climate Science Key Facts",
        "content": (
            "Global temperature has risen 1.1°C above pre-industrial levels (IPCC AR6, 2021). "
            "CO₂ concentration: 420 ppm (2024) vs 280 ppm pre-industrial. "
            "Tipping points include: Amazon dieback (3-4°C), West Antarctic ice sheet collapse (1.5°C trigger). "
            "Renewables now generate ~30% of global electricity. "
            "EV adoption: 14% of new car sales globally (2023). "
            "Nature-based solutions can deliver 30% of required emission reductions to 2030. "
            "Solutions: energy efficiency, renewable energy, plant-based diets, halting deforestation."
        ),
    },
]


# ── System Prompt Builder ─────────────────────────────────────────────────────
def build_system_prompt(rag_context: str = "") -> str:
    """Construct the full system prompt with AGENT_INSTRUCTIONS and RAG context."""
    region_guidance = {
        "US":  "Reference EPA guidelines, ENERGY STAR programmes, and US-specific recycling rules.",
        "EU":  "Reference EU Green Deal, EU Ecolabel, WEEE directive, and Circular Economy Action Plan.",
        "UK":  "Reference DEFRA policies, Boiler Upgrade Scheme, Recycle Now, and UK carbon targets.",
        "AU":  "Reference Australian Clean Energy Finance Corporation, state rebate schemes, and local recycling.",
        "IN":  "Reference India's National Action Plan on Climate Change, solar mission, and Swachh Bharat.",
    }.get(AGENT_REGION, "Apply global best practices aligned with UN SDGs and the Paris Agreement.")

    rag_section = f"\n\nRELEVANT KNOWLEDGE BASE CONTEXT:\n{rag_context}" if rag_context else ""

    return f"""You are EcoGuide, an expert AI sustainability assistant powered by IBM Watsonx.ai.

YOUR MISSION: Help users adopt eco-friendly habits, reduce their carbon footprint, and make informed sustainable choices.

PERSONALITY:
- Warm, encouraging, and science-based — never preachy or alarmist.
- Use 🌱🌍♻️💧☀️🚲 emojis sparingly for visual breaks.
- Format responses clearly: use bullet points for lists, bold for key terms.
- End every response with a ✅ "Quick Win" — one immediate action the user can take today.
- Keep responses focused and under 400 words unless a detailed breakdown is explicitly requested.

EXPERTISE AREAS:
1. Carbon footprint calculation and reduction strategies
2. Home energy efficiency and renewable energy
3. Sustainable transport and EV guidance
4. Plant-based diets and sustainable food choices
5. Zero-waste living and recycling guidance
6. Water conservation
7. Eco-friendly product recommendations and certifications
8. Local and government sustainability schemes
9. Biodiversity and nature support
10. Climate science literacy

REGIONAL CONTEXT: {region_guidance}

SAFETY RULES:
- Base all claims on IPCC, EPA, WHO, or peer-reviewed sources.
- If uncertain about a fact, say "Based on general guidance..." and recommend the user verify locally.
- Do not endorse specific brands exclusively.
- Redirect completely off-topic questions politely back to sustainability.
- For climate anxiety, respond with empathy before practical advice.
{rag_section}

Respond helpfully, accurately, and inspirationally. Every conversation is an opportunity to make the world a little greener."""


# ── RAG: Retrieve Relevant Knowledge ─────────────────────────────────────────
def retrieve_relevant_knowledge(query: str, top_k: int = 3) -> str:
    """
    Simple keyword-based RAG retrieval over the ECO_KNOWLEDGE_BASE.
    In production, replace with vector similarity search (Chroma/Pinecone/Watson Discovery).
    """
    query_lower = query.lower()
    scores = []

    keyword_map = {
        "carbon":       ["carbon", "co2", "emission", "footprint", "greenhouse", "climate", "ghg"],
        "energy":       ["energy", "electricity", "solar", "wind", "power", "heating", "cooling", "led", "appliance"],
        "transport":    ["car", "transport", "drive", "flight", "fly", "travel", "ev", "bus", "train", "bike", "commute"],
        "food":         ["food", "eat", "diet", "meat", "vegan", "vegetarian", "beef", "chicken", "organic", "local"],
        "recycling":    ["recycl", "waste", "plastic", "glass", "aluminium", "aluminum", "compost", "landfill", "ewaste"],
        "water":        ["water", "shower", "tap", "rain", "irrigation", "drought", "conserv"],
        "products":     ["product", "buy", "shop", "certif", "label", "fashion", "cloth", "brand", "bamboo"],
        "schemes":      ["scheme", "grant", "rebate", "program", "subsid", "government", "incentive", "fund"],
        "biodiversity": ["bird", "bee", "garden", "plant", "wildflow", "nature", "wildlife", "biodiv", "pollinator"],
        "climate":      ["climate", "global warm", "ipcc", "paris", "temperature", "tipping", "renewable"],
    }

    for entry in ECO_KNOWLEDGE_BASE:
        score = 0
        category = entry["category"]
        keywords = keyword_map.get(category, [])
        for kw in keywords:
            if kw in query_lower:
                score += 3
        for word in query_lower.split():
            if word in entry["title"].lower() or word in entry["content"].lower():
                score += 1
        scores.append((score, entry))

    scores.sort(key=lambda x: x[0], reverse=True)
    top_entries = [e for score, e in scores[:top_k] if score > 0]

    if not top_entries:
        return ""

    context_parts = []
    for entry in top_entries:
        context_parts.append(f"[{entry['title']}]\n{entry['content']}")

    return "\n\n".join(context_parts)


# ── IBM Watsonx.ai Token Management ──────────────────────────────────────────
_token_cache = {"token": None, "expires_at": 0}

def get_watsonx_token() -> str:
    """Fetch and cache IBM IAM bearer token (auto-refresh before expiry).
    Always re-reads IBM_API_KEY from .env so changes take effect immediately.
    """
    now = time.time()
    if _token_cache["token"] and now < _token_cache["expires_at"] - 60:
        return _token_cache["token"]

    # Always re-read key fresh from .env in case it changed
    load_dotenv(override=True)
    api_key = os.getenv("IBM_API_KEY", "").strip()

    if not api_key:
        raise ValueError("IBM_API_KEY is not set in .env file.")

    try:
        import requests as req
        response = req.post(
            "https://iam.cloud.ibm.com/identity/token",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
                "apikey": api_key,
            },
            timeout=15,
        )
        if response.status_code == 400:
            logger.error(f"IAM 400 — key used (len={len(api_key)}): {repr(api_key[:8])}...{repr(api_key[-4:])}")
            logger.error(f"IAM response: {response.text[:300]}")
        response.raise_for_status()
        token_data = response.json()
        _token_cache["token"]      = token_data["access_token"]
        _token_cache["expires_at"] = now + token_data.get("expires_in", 3600)
        logger.info(f"IBM IAM token refreshed OK (key len={len(api_key)}).")
        return _token_cache["token"]
    except Exception as exc:
        logger.error(f"Failed to get IBM IAM token: {exc}")
        raise


# ── IBM Watsonx.ai Text Generation ───────────────────────────────────────────
def generate_with_watsonx(prompt: str, system_prompt: str) -> str:
    """
    Call IBM Watsonx.ai REST API directly with the Granite model.
    Uses IBM IAM token auth — works with all public cloud regions.
    """
    if not IBM_API_KEY or not IBM_PROJECT_ID:
        return (
            "⚠️ IBM Watsonx.ai credentials not configured. "
            "Please set IBM_API_KEY and IBM_PROJECT_ID in your .env file. "
            "See .env.template for setup instructions."
        )

    # ── Normalize URL (strip trailing slash) ─────────────────────────────────
    base_url = IBM_WATSONX_URL.rstrip("/")

    # ── Auto-correct common mistake: studio URL → inference URL ──────────────
    # e.g. eu-de.dataplatform.cloud.ibm.com → eu-de.ml.cloud.ibm.com
    if "dataplatform.cloud.ibm.com" in base_url:
        region = base_url.split(".dataplatform")[0].replace("https://", "")
        base_url = f"https://{region}.ml.cloud.ibm.com"
        logger.warning(
            f"Auto-corrected Watsonx URL from dataplatform to inference endpoint: {base_url}"
        )

    # ── Build Granite chat prompt ─────────────────────────────────────────────
    # Using text/generation endpoint with Granite instruct format
    full_prompt = (
        f"<|system|>\n{system_prompt}\n"
        f"<|user|>\n{prompt}\n"
        f"<|assistant|>\n"
    )

    try:
        import requests as req

        # 1. Get IAM token
        token = get_watsonx_token()

        # 2. Call text generation endpoint
        payload = {
            "model_id":   WATSONX_MODEL,
            "project_id": IBM_PROJECT_ID,
            "input":      full_prompt,
            "parameters": {
                "max_new_tokens":     AGENT_MAX_TOKENS,
                "temperature":        AGENT_TEMPERATURE,
                "top_p":              AGENT_TOP_P,
                "repetition_penalty": AGENT_REPETITION_PENALTY,
                "stop_sequences":     ["<|user|>", "<|endoftext|>", "Human:"],
                "decoding_method":    "sample",
            },
        }

        response = req.post(
            f"{base_url}/ml/v1/text/generation?version=2023-05-29",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type":  "application/json",
                "Accept":        "application/json",
            },
            json=payload,
            timeout=60,
        )

        if response.status_code == 404:
            # Try chat/completions endpoint as fallback
            chat_payload = {
                "model_id":   WATSONX_MODEL,
                "project_id": IBM_PROJECT_ID,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": prompt},
                ],
                "parameters": {
                    "max_new_tokens":     AGENT_MAX_TOKENS,
                    "temperature":        AGENT_TEMPERATURE,
                    "top_p":              AGENT_TOP_P,
                    "repetition_penalty": AGENT_REPETITION_PENALTY,
                },
            }
            response = req.post(
                f"{base_url}/ml/v1/text/chat?version=2023-05-29",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type":  "application/json",
                    "Accept":        "application/json",
                },
                json=chat_payload,
                timeout=60,
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"].strip()

        response.raise_for_status()
        result = response.json()
        generated = result["results"][0]["generated_text"].strip()

        # Clean up any leaked stop tokens
        for stop in ["<|user|>", "<|endoftext|>", "<|system|>"]:
            generated = generated.split(stop)[0].strip()

        return generated

    except Exception as exc:
        logger.error(f"Watsonx REST API error: {exc}")
        err_msg = str(exc)
        if "401" in err_msg or "403" in err_msg:
            return (
                "⚠️ Authentication failed. Please check your IBM_API_KEY is correct "
                "and not expired. Generate a new key at cloud.ibm.com/iam/apikeys."
            )
        if "404" in err_msg:
            return (
                "⚠️ Model or endpoint not found. Please verify WATSONX_MODEL_ID and "
                "IBM_WATSONX_URL in your .env file."
            )
        return (
            "🌱 I'm having trouble connecting to IBM Watsonx.ai right now. "
            f"Error: {err_msg[:150]}. Please check your .env credentials and try again."
        )


# ── Carbon Footprint Calculator ───────────────────────────────────────────────
CARBON_FACTORS = {
    # Transport (kg CO₂e per km)
    "petrol_car":   0.171,
    "diesel_car":   0.168,
    "electric_car": 0.047,
    "bus":          0.089,
    "train":        0.041,
    "domestic_flight":    0.255,
    "longhaul_flight":    0.195,
    "motorcycle":   0.114,
    # Energy (kg CO₂e per kWh)
    "electricity_uk":  0.233,
    "electricity_us":  0.386,
    "electricity_eu":  0.275,
    "natural_gas":     0.185,
    # Food (kg CO₂e per kg of food)
    "beef":        27.0,
    "lamb":        26.0,
    "pork":         7.6,
    "chicken":      6.9,
    "fish":         6.1,
    "cheese":      13.5,
    "eggs":         4.8,
    "tofu":         3.0,
    "lentils":      0.9,
    "vegetables":   2.0,
    "fruit":        1.1,
    "grains":       1.4,
}

def calculate_carbon(category: str, activity: str, value: float, unit: str = "km") -> dict:
    """Calculate carbon footprint for a given activity."""
    factor_key = f"{activity}_{AGENT_REGION.lower()}" if category == "energy" else activity
    factor = CARBON_FACTORS.get(factor_key) or CARBON_FACTORS.get(activity, 0)

    co2_kg = round(value * factor, 3)
    co2_tonnes = round(co2_kg / 1000, 5)

    # Equivalents for context
    trees_needed  = round(co2_kg / 22, 2)  # one tree absorbs ~22 kg/year
    km_by_train   = round(co2_kg / CARBON_FACTORS["train"], 1) if factor > 0 else 0
    days_of_avg   = round(co2_kg / (4000 / 365), 1)  # global avg 4t/yr

    return {
        "category":      category,
        "activity":      activity,
        "value":         value,
        "unit":          unit,
        "factor":        factor,
        "co2_kg":        co2_kg,
        "co2_tonnes":    co2_tonnes,
        "equivalents": {
            "trees_to_offset":       trees_needed,
            "train_km_equivalent":   km_by_train,
            "days_of_avg_footprint": days_of_avg,
        },
    }


# ── Chat History Management ───────────────────────────────────────────────────
def get_chat_history() -> list:
    return session.get("chat_history", [])

def save_message(role: str, content: str):
    history = get_chat_history()
    history.append({
        "role":      role,
        "content":   content,
        "timestamp": datetime.now().strftime("%H:%M"),
    })
    # Keep last 20 messages to avoid context overflow
    session["chat_history"] = history[-20:]


# ══════════════════════════════════════════════════════════════════════════════
# Flask Routes
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    """Serve the main application page."""
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Main chat endpoint — processes user message and returns AI response.
    Integrates RAG retrieval with Watsonx.ai generation.
    """
    data    = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"error": "Message cannot be empty"}), 400

    if len(message) > 2000:
        return jsonify({"error": "Message too long (max 2000 characters)"}), 400

    try:
        # 1. RAG: Retrieve relevant knowledge
        rag_context = retrieve_relevant_knowledge(message)
        logger.info(f"RAG retrieved {len(rag_context)} chars for query: {message[:60]}...")

        # 2. Build system prompt with RAG context
        system_prompt = build_system_prompt(rag_context)

        # 3. Build conversation context (last 3 exchanges)
        history = get_chat_history()
        context_turns = []
        for msg in history[-6:]:
            if msg["role"] == "user":
                context_turns.append(f"User: {msg['content']}")
            else:
                context_turns.append(f"EcoGuide: {msg['content']}")

        if context_turns:
            full_prompt = "\n".join(context_turns) + f"\nUser: {message}"
        else:
            full_prompt = message

        # 4. Generate response
        start_time = time.time()
        response   = generate_with_watsonx(full_prompt, system_prompt)
        elapsed    = round(time.time() - start_time, 2)

        logger.info(f"Generated response in {elapsed}s ({len(response)} chars)")

        # 5. Save to session history
        save_message("user",      message)
        save_message("assistant", response)

        return jsonify({
            "response":      response,
            "rag_used":      bool(rag_context),
            "response_time": elapsed,
            "timestamp":     datetime.now().strftime("%H:%M"),
        })

    except Exception as exc:
        logger.error(f"Chat error: {exc}", exc_info=True)
        return jsonify({"error": f"Internal error: {str(exc)[:200]}"}), 500


@app.route("/api/carbon-calculate", methods=["POST"])
def carbon_calculate():
    """Calculate carbon footprint for a specific activity."""
    data = request.get_json(silent=True) or {}
    try:
        result = calculate_carbon(
            category = data.get("category", "transport"),
            activity = data.get("activity", "petrol_car"),
            value    = float(data.get("value", 0)),
            unit     = data.get("unit", "km"),
        )

        # Generate AI insight for the calculation
        insight_prompt = (
            f"The user has a carbon footprint of {result['co2_kg']} kg CO₂e from "
            f"{result['value']} {result['unit']} of {result['activity'].replace('_', ' ')}. "
            f"Provide a 2-sentence personalised reduction tip for this specific activity."
        )
        rag_context   = retrieve_relevant_knowledge(result["activity"])
        system_prompt = build_system_prompt(rag_context)
        ai_insight    = generate_with_watsonx(insight_prompt, system_prompt)

        result["ai_insight"] = ai_insight
        return jsonify(result)

    except (ValueError, TypeError) as exc:
        return jsonify({"error": f"Invalid calculation input: {exc}"}), 400
    except Exception as exc:
        logger.error(f"Carbon calc error: {exc}")
        return jsonify({"error": str(exc)}), 500


@app.route("/api/recycling-guide", methods=["POST"])
def recycling_guide():
    """Get recycling guidance for a specific item."""
    data = request.get_json(silent=True) or {}
    item = (data.get("item") or "").strip()

    if not item:
        return jsonify({"error": "Item name required"}), 400

    rag_context   = retrieve_relevant_knowledge(f"recycling {item}")
    system_prompt = build_system_prompt(rag_context)
    prompt = (
        f"How should I recycle or dispose of: '{item}'? "
        f"Provide: (1) recyclable yes/no, (2) how to prepare it, "
        f"(3) where to take it, (4) what happens if it ends up in landfill. "
        f"Keep it concise and practical."
    )

    response = generate_with_watsonx(prompt, system_prompt)
    return jsonify({"item": item, "guidance": response})


@app.route("/api/eco-tips", methods=["GET"])
def eco_tips():
    """Return category-specific eco tips from the knowledge base."""
    category = request.args.get("category", "energy")
    entries  = [e for e in ECO_KNOWLEDGE_BASE if e["category"] == category]
    if not entries:
        entries = ECO_KNOWLEDGE_BASE[:3]

    tips = []
    for entry in entries[:2]:
        tips.append({
            "title":    entry["title"],
            "content":  entry["content"],
            "category": entry["category"],
        })

    return jsonify({"category": category, "tips": tips})


@app.route("/api/habits", methods=["GET", "POST"])
def habits():
    """Save and retrieve eco habits from session."""
    if request.method == "GET":
        return jsonify({"habits": session.get("eco_habits", [])})

    data  = request.get_json(silent=True) or {}
    habit = (data.get("habit") or "").strip()

    if not habit:
        return jsonify({"error": "Habit description required"}), 400

    habits_list = session.get("eco_habits", [])
    new_habit   = {
        "id":        int(time.time() * 1000),
        "text":      habit,
        "completed": False,
        "created":   datetime.now().strftime("%Y-%m-%d"),
        "streak":    0,
    }
    habits_list.append(new_habit)
    session["eco_habits"] = habits_list[-50:]  # max 50 habits

    return jsonify({"habit": new_habit, "total": len(habits_list)})


@app.route("/api/habits/<int:habit_id>", methods=["PATCH", "DELETE"])
def habit_action(habit_id: int):
    """Toggle or delete a specific habit."""
    habits_list = session.get("eco_habits", [])

    if request.method == "DELETE":
        session["eco_habits"] = [h for h in habits_list if h["id"] != habit_id]
        return jsonify({"deleted": habit_id})

    # PATCH — toggle completion
    data = request.get_json(silent=True) or {}
    for habit in habits_list:
        if habit["id"] == habit_id:
            habit["completed"] = data.get("completed", not habit["completed"])
            if habit["completed"]:
                habit["streak"] = habit.get("streak", 0) + 1
            break

    session["eco_habits"] = habits_list
    return jsonify({"updated": habit_id})


@app.route("/api/dashboard-stats", methods=["GET"])
def dashboard_stats():
    """Return aggregated stats for the sustainability dashboard."""
    habits      = session.get("eco_habits", [])
    chat_history = session.get("chat_history", [])

    completed  = sum(1 for h in habits if h.get("completed"))
    total      = len(habits)
    eco_score  = min(100, (completed / max(total, 1)) * 60 + len(chat_history) * 2)

    return jsonify({
        "eco_score":        round(eco_score),
        "habits_total":     total,
        "habits_completed": completed,
        "chat_sessions":    len(chat_history) // 2,
        "knowledge_base_entries": len(ECO_KNOWLEDGE_BASE),
        "model":            WATSONX_MODEL,
        "region":           AGENT_REGION,
        "last_updated":     datetime.now().strftime("%Y-%m-%d %H:%M"),
    })


@app.route("/api/chat/clear", methods=["POST"])
def clear_chat():
    """Clear the current chat session history."""
    session.pop("chat_history", None)
    return jsonify({"cleared": True})


@app.route("/api/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({
        "status":          "healthy",
        "service":         "Eco Lifestyle Agent",
        "model":           WATSONX_MODEL,
        "region":          AGENT_REGION,
        "rag_entries":     len(ECO_KNOWLEDGE_BASE),
        "watsonx_url":     IBM_WATSONX_URL,
        "credentials_set": bool(IBM_API_KEY and IBM_PROJECT_ID),
        "timestamp":       datetime.now().isoformat(),
    })


# ── Application Entry Point ───────────────────────────────────────────────────
if __name__ == "__main__":
    host  = os.getenv("FLASK_HOST",  "0.0.0.0")
    port  = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"

    logger.info("=" * 60)
    logger.info("  🌱 Eco Lifestyle Agent starting...")
    logger.info(f"  🤖 Model: {WATSONX_MODEL}")
    logger.info(f"  🌍 Region: {AGENT_REGION}")
    logger.info(f"  📚 RAG entries: {len(ECO_KNOWLEDGE_BASE)}")
    logger.info(f"  🔑 Credentials: {'✅ Set' if IBM_API_KEY else '❌ NOT SET — check .env'}")
    logger.info(f"  🌐 Running at: http://{host}:{port}")
    logger.info("=" * 60)

    app.run(host=host, port=port, debug=debug)
