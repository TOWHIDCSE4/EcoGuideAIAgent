# 🌱 Eco Lifestyle Agent
### AI-Powered Sustainability Advisor • IBM Watsonx.ai + Granite Models + Flask

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-green)](https://flask.palletsprojects.com)
[![IBM Watsonx.ai](https://img.shields.io/badge/IBM-Watsonx.ai-0062FF)](https://www.ibm.com/watsonx)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple)](https://getbootstrap.com)

---

## 🌍 Overview

**Eco Lifestyle Agent** is a full-stack AI-powered web application that helps users
adopt sustainable habits, calculate their carbon footprint, and get personalised
eco-friendly recommendations — all powered by **IBM Watsonx.ai Granite 3** models
with **Retrieval-Augmented Generation (RAG)** for accurate, knowledge-grounded advice.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 💬 **AI Chat (EcoGuide)** | Ask anything about sustainability — powered by IBM Granite 3 + RAG |
| 📊 **Sustainability Dashboard** | Eco score, habit progress, stats at a glance |
| 🧮 **Carbon Calculator** | Calculate CO₂ for transport, energy, and food with AI tips |
| ✅ **Habit Tracker** | Add, complete, and track eco habits with streaks |
| ♻️ **Recycling Guide** | AI guidance on recycling any item with quick-reference cards |
| 🛒 **Green Products** | Certified sustainable product recommendations |
| 🏛️ **Local Eco Schemes** | US, UK, EU, and global government grants and programmes |
| 🌙 **Dark Mode** | Full dark/light theme toggle with persistent preference |
| 📱 **Mobile Responsive** | Works on all screen sizes with collapsible sidebar |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     USER BROWSER                                 │
│  Bootstrap 5 + Vanilla JS + Custom CSS (Dark/Light Mode)        │
│  Chat UI │ Dashboard │ Carbon Calc │ Habits │ Recycling │ etc.  │
└──────────────────────┬──────────────────────────────────────────┘
                       │ HTTP / REST JSON API
┌──────────────────────▼──────────────────────────────────────────┐
│                   FLASK BACKEND  (app.py)                        │
│                                                                  │
│  ┌─────────────────┐    ┌──────────────────┐                    │
│  │  Chat API        │    │  Carbon Calc API  │                   │
│  │  /api/chat       │    │  /api/carbon-calc │                   │
│  └────────┬────────┘    └──────────────────┘                    │
│           │                                                       │
│  ┌────────▼────────────────────────────────┐                    │
│  │         RAG ENGINE                       │                    │
│  │  1. retrieve_relevant_knowledge(query)   │                    │
│  │  2. Keyword scoring over Knowledge Base  │                    │
│  │  3. Top-K context injection into prompt  │                    │
│  └────────┬────────────────────────────────┘                    │
│           │                                                       │
│  ┌────────▼────────────────────────────────┐                    │
│  │         AGENT PROMPT BUILDER             │                    │
│  │  build_system_prompt(rag_context)        │                    │
│  │  AGENT_INSTRUCTIONS + Regional Config   │                    │
│  │  + Safety Rules + RAG Context           │                    │
│  └────────┬────────────────────────────────┘                    │
└───────────┼─────────────────────────────────────────────────────┘
            │ ibm-watsonx-ai SDK / REST API
┌───────────▼─────────────────────────────────────────────────────┐
│               IBM WATSONX.AI CLOUD                               │
│                                                                  │
│  ┌──────────────────────────────────┐                           │
│  │  IBM Granite 3 Model              │                           │
│  │  ibm/granite-3-8b-instruct        │                           │
│  │  Max tokens: 1024                 │                           │
│  │  Temperature: 0.7                 │                           │
│  └──────────────────────────────────┘                           │
│                                                                  │
│  IBM Cloud IAM Authentication (API Key)                          │
└─────────────────────────────────────────────────────────────────┘

ECO KNOWLEDGE BASE (RAG)
═════════════════════════
10 curated knowledge entries covering:
  kb001 │ Carbon footprint benchmarks (IPCC, EPA)
  kb002 │ Home energy saving tips
  kb003 │ Transport emissions data
  kb004 │ Food & diet carbon footprint
  kb005 │ Recycling guide & best practices
  kb006 │ Water conservation strategies
  kb007 │ Sustainable product certifications
  kb008 │ Government & community eco schemes
  kb009 │ Supporting biodiversity at home
  kb010 │ Climate science key facts
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- IBM Cloud account with Watsonx.ai access
- IBM API Key and Project ID

### 1. Clone and Setup

```bash
git clone https://github.com/your-org/eco-lifestyle-agent
cd eco-lifestyle-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate          # Linux/macOS
# OR
.\venv\Scripts\Activate.ps1       # Windows PowerShell

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy template
cp .env.template .env

# Edit .env with your IBM credentials
# Required:
IBM_API_KEY=your_ibm_cloud_api_key
IBM_PROJECT_ID=your_watsonx_project_id
```

**How to get IBM credentials:**
1. Sign up at [cloud.ibm.com](https://cloud.ibm.com)
2. Go to **Manage → Access (IAM) → API Keys** → Create new key
3. Open [Watsonx.ai](https://dataplatform.cloud.ibm.com/) → Create a project
4. Copy the Project ID from project Settings page

### 3. Run Locally

```bash
python app.py
```

Open `http://localhost:5000` in your browser.

---

## ⚙️ AGENT_INSTRUCTIONS — Customising Agent Behaviour

The `AGENT_INSTRUCTIONS` section at the top of [`app.py`](app.py) lets you control:

| Setting | What It Controls |
|---------|-----------------|
| **Persona & Tone** | EcoGuide's name, communication style, emoji usage |
| **Sustainability Scope** | Topics the agent covers (energy, food, transport, etc.) |
| **Safety & Guardrails** | Source requirements, off-topic handling, fact-checking rules |
| **Regional Preferences** | US/EU/UK/AU specific guidance and regulations |
| **Response Format** | Length, structure, Quick Win requirement |

**Changing the region** (also via `.env`):
```bash
AGENT_REGION=UK   # US, EU, UK, AU, IN
```

**Changing the model:**
```bash
WATSONX_MODEL_ID=ibm/granite-3-2b-instruct   # Faster, lighter
WATSONX_MODEL_ID=ibm/granite-3-8b-instruct   # Default, more capable
```

**Tuning response style:**
```bash
AGENT_TEMPERATURE=0.3    # More factual, less creative
AGENT_TEMPERATURE=0.9    # More creative, varied responses
AGENT_MAX_TOKENS=512     # Shorter responses
AGENT_MAX_TOKENS=2048    # Longer, more detailed responses
```

---

## 📁 Project Structure

```
eco-lifestyle-agent/
├── app.py                    # Flask backend + AGENT_INSTRUCTIONS + RAG
├── requirements.txt          # Python dependencies
├── Procfile                  # Heroku/Railway deployment
├── .env.template             # Environment variable template
├── .env                      # Your secrets (NOT in git)
├── .gitignore
├── README.md
├── templates/
│   └── index.html            # Main HTML + all panels
└── static/
    ├── css/
    │   └── style.css         # Custom CSS + Dark Mode + Animations
    └── js/
        └── app.js            # Frontend logic + API calls
```

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Send message to EcoGuide AI |
| `POST` | `/api/carbon-calculate` | Calculate carbon footprint + AI tip |
| `POST` | `/api/recycling-guide` | Get recycling guidance for an item |
| `GET`  | `/api/eco-tips?category=` | Get tips for a category |
| `GET`  | `/api/habits` | Get saved eco habits |
| `POST` | `/api/habits` | Add a new eco habit |
| `PATCH`| `/api/habits/<id>` | Toggle habit completion |
| `DELETE`| `/api/habits/<id>` | Delete a habit |
| `GET`  | `/api/dashboard-stats` | Get dashboard statistics |
| `POST` | `/api/chat/clear` | Clear chat history |
| `GET`  | `/api/health` | Health check |

### Example: Chat Request
```json
POST /api/chat
{
  "message": "How can I reduce my home energy bills?"
}
```

```json
{
  "response": "🏠 Great question! Here are the most impactful home energy reductions...",
  "rag_used": true,
  "response_time": 2.4,
  "timestamp": "14:35"
}
```

### Example: Carbon Calculation
```json
POST /api/carbon-calculate
{
  "category": "transport",
  "activity": "petrol_car",
  "value": 100,
  "unit": "km"
}
```

```json
{
  "co2_kg": 17.1,
  "co2_tonnes": 0.0171,
  "equivalents": {
    "trees_to_offset": 0.78,
    "train_km_equivalent": 416.8,
    "days_of_avg_footprint": 1.6
  },
  "ai_insight": "Switching to an EV for this 100km trip would reduce emissions by 72%..."
}
```

---

## 🔧 Extending the Knowledge Base

The RAG knowledge base in `app.py` uses the `ECO_KNOWLEDGE_BASE` list.
To add more entries:

```python
{
    "id": "kb011",
    "category": "energy",       # Used for keyword routing
    "title": "Your Topic Title",
    "content": "Detailed factual content here. Include numbers, sources, best practices.",
},
```

**For production RAG**, replace the keyword-based retrieval with a vector database:
- **Chroma** (local): `pip install chromadb`
- **Pinecone** (cloud): `pip install pinecone-client`
- **IBM Watson Discovery**: Enterprise-grade with IBM Cloud integration

---

## ☁️ Deployment

### Option A: Heroku

```bash
heroku create your-eco-agent
heroku config:set IBM_API_KEY=your_key
heroku config:set IBM_PROJECT_ID=your_id
heroku config:set FLASK_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
git push heroku main
```

### Option B: Railway

```bash
# Connect GitHub repo on railway.app
# Set env vars in Railway dashboard
# Auto-deploys on push
```

### Option C: IBM Code Engine

```bash
# Build container
docker build -t eco-agent .

# Push to IBM Container Registry
ibmcloud cr push us.icr.io/your-namespace/eco-agent

# Deploy to Code Engine
ibmcloud ce app create --name eco-agent \
  --image us.icr.io/your-namespace/eco-agent \
  --env IBM_API_KEY=your_key \
  --env IBM_PROJECT_ID=your_id
```

### Option D: Docker (local/server)

```bash
docker build -t eco-lifestyle-agent .
docker run -p 5000:5000 \
  -e IBM_API_KEY=your_key \
  -e IBM_PROJECT_ID=your_id \
  eco-lifestyle-agent
```

---

## 🔒 Security Notes

- **NEVER** commit your `.env` file or API keys to git
- Use a strong, random `FLASK_SECRET_KEY` in production
- Set `FLASK_DEBUG=False` in production
- Use HTTPS in production (handled by Heroku/Railway/Code Engine automatically)
- Consider rate-limiting the `/api/chat` endpoint for public deployments

---

## 📊 Sustainability Data Sources

All knowledge base content is sourced from:
- **IPCC AR6 (2021)** — Intergovernmental Panel on Climate Change
- **US EPA** — United States Environmental Protection Agency
- **UK DEFRA** — Department for Environment, Food & Rural Affairs
- **EU Green Deal** — European Commission
- **OurWorldInData.org** — Research on global emissions and energy
- **Project Drawdown** — Solutions to climate change

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-eco-feature`)
3. Add new knowledge base entries or UI features
4. Ensure `.env` is never committed
5. Submit a pull request

---

## 📄 License

MIT License — See [LICENSE](LICENSE) for details.

---

*Built with 💚 for a greener planet • Powered by IBM Watsonx.ai*
