# 🤖 LinkedIn AI Agent

> Daily LinkedIn post generator powered by **LangGraph + Groq (llama-3.3-70b) + FastAPI**

Every morning at **8:00 AM**, the agent:
1. Picks an AI topic automatically
2. Researches it using Groq LLM
3. Writes + refines a LinkedIn post
4. Emails it to you with **✅ Approve** and **🗑️ Delete** buttons
5. On Approve → auto-posts to LinkedIn (optional)

---

## 📁 Project Structure

```
linkedin_agent/
├── main.py                  ← FastAPI app + scheduler
├── agents/
│   └── linkedin_agent.py    ← LangGraph agent (4 nodes)
├── utils/
│   ├── email_sender.py      ← HTML email with approve/delete buttons
│   ├── post_store.py        ← JSON-based post storage
│   └── linkedin_poster.py   ← LinkedIn API integration
├── data/
│   └── posts.json           ← Auto-created, stores all posts
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚡ Setup in VS Code (5 minutes)

### Step 1 — Clone / Open in VS Code
Open the `linkedin_agent` folder in VS Code.

### Step 2 — Create virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Configure your .env
```bash
cp .env.example .env
```

Now edit `.env` and fill in your values:

```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
GMAIL_SENDER=yourname@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
YOUR_EMAIL=yourname@gmail.com
APP_BASE_URL=http://localhost:8000
SECRET_TOKEN=mySecretToken123
```

### Step 5 — Run the app
```bash
uvicorn main:app --reload
```

Open browser: **http://localhost:8000**

---

## 🔑 Getting Your API Keys

### Groq API Key (Free)
1. Go to https://console.groq.com
2. Sign up → API Keys → Create key
3. Copy and paste into `.env`

### Gmail App Password (for sending emails)
1. Go to your Google Account → Security
2. Enable **2-Step Verification** (required)
3. Search for **"App Passwords"**
4. Select app: **Mail** | Device: **Other** → type "LinkedIn Agent"
5. Copy the 16-character password into `.env`

### LinkedIn Access Token (optional — for auto-posting)
1. Go to https://www.linkedin.com/developers/
2. Create an app
3. Request permission: **"Share on LinkedIn"** (w_member_social)
4. Use OAuth 2.0 to get your access token
5. Paste into `LINKEDIN_ACCESS_TOKEN` in `.env`

> **Note:** Without the LinkedIn token, auto-posting is disabled.
> You can still copy the post from the email and post manually.

---

## 🚀 API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/` | Dashboard UI |
| GET | `/generate/now` | Trigger generation manually |
| POST | `/generate/custom` | Generate on a custom topic |
| GET | `/action/approve` | Approve + post to LinkedIn |
| GET | `/action/delete` | Delete / skip today's post |
| GET | `/posts` | List all generated posts (JSON) |
| GET | `/health` | Scheduler status + next run time |
| GET | `/docs` | Swagger API documentation |

### Custom topic example:
```bash
curl -X POST http://localhost:8000/generate/custom \
  -H "Content-Type: application/json" \
  -d '{"topic": "Why vector databases are replacing traditional search"}'
```

---

## 🧠 LangGraph Agent Flow

```
START
  ↓
[research_node]      ← Groq researches the topic deeply
  ↓
[write_draft_node]   ← Writes a LinkedIn post draft
  ↓
[refine_post_node]   ← Edits and polishes for engagement
  ↓
[generate_hashtags]  ← Creates 10-12 optimized hashtags
  ↓
END → Email sent to you
```

---

## 📧 Email Workflow

```
8:00 AM
  ↓
Agent generates post
  ↓
Email sent to YOUR_EMAIL
  ↓
You receive email with:
  ✅ Approve button → calls /action/approve → posts to LinkedIn
  🗑️ Delete button  → calls /action/delete → discards post
```

---

## 🛑 Important Notes

- The app must be **running** when you click email buttons (since buttons call localhost:8000)
- For production deployment, use a cloud server and update `APP_BASE_URL` in `.env`
- Posts are stored in `data/posts.json` automatically
- 25 AI topics rotate daily — you can add more in `agents/linkedin_agent.py`

---

## 🐛 Troubleshooting

**Email not sending?**
- Make sure you used an **App Password**, not your real Gmail password
- Check that 2-Step Verification is enabled on Google Account

**Groq error?**
- Verify `GROQ_API_KEY` starts with `gsk_`
- Check your Groq usage limits at console.groq.com

**Approve button doesn't work?**
- Make sure the FastAPI app is running on port 8000
- Check `APP_BASE_URL=http://localhost:8000` in .env
