"""
main.py  —  LinkedIn AI Agent
FastAPI app with LangGraph agent, scheduler, and email approve/delete workflow.

Run: uvicorn main:app --reload
"""

import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

load_dotenv()

from agents.linkedin_agent import run_agent, get_daily_topic
from utils.email_sender import send_post_email
from utils.post_store import save_post, get_post, update_status, list_posts
from utils.linkedin_poster import post_to_linkedin


# ── Scheduler ────────────────────────────────────────────────────────────────

scheduler = AsyncIOScheduler()


async def daily_job():
    """Runs every morning at 8 AM — generates post and emails it."""
    print(f"\n🤖 [{datetime.now().strftime('%H:%M:%S')}] Daily agent triggered...")
    try:
        result = run_agent()
        post_id = str(uuid.uuid4())[:8]

        save_post(post_id, result["topic"], result["post"], result["hashtags"])

        await send_post_email(
            topic=result["topic"],
            post=result["post"],
            hashtags=result["hashtags"],
            post_id=post_id,
        )
        print(f"✅ Post generated and emailed! ID: {post_id}")
    except Exception as e:
        print(f"❌ Daily job failed: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schedule daily job at 8:00 AM
    scheduler.add_job(
        daily_job,
        CronTrigger(hour=8, minute=0),
        id="daily_linkedin_post",
        replace_existing=True,
    )
    scheduler.start()
    print("⏰ Scheduler started — daily post at 8:00 AM")
    yield
    scheduler.shutdown()


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="LinkedIn AI Agent",
    description="LangGraph-powered daily LinkedIn post generator",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Models ────────────────────────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    topic: str | None = None


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    posts = list_posts()
    posts_html = ""
    for p in reversed(posts[-10:]):
        color = {"pending": "#f59e0b", "approved": "#10b981", "deleted": "#ef4444"}.get(p["status"], "#888")
        posts_html += f"""
        <div style="border:1px solid #e5e7eb; border-radius:8px; padding:16px; margin-bottom:12px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <strong style="font-size:14px;">{p['topic'][:60]}...</strong>
            <span style="background:{color}22; color:{color}; padding:2px 10px;
                         border-radius:20px; font-size:12px; font-weight:600;">
              {p['status'].upper()}
            </span>
          </div>
          <p style="font-size:13px; color:#6b7280;">ID: {p['id']} &nbsp;|&nbsp; {p.get('created_at','')[:16]}</p>
        </div>
        """

    return f"""
    <!DOCTYPE html><html>
    <head><title>LinkedIn AI Agent</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
      body {{ font-family: -apple-system, sans-serif; background:#f0f2f5;
               padding:24px; max-width:800px; margin:0 auto; }}
      h1 {{ color:#0A66C2; margin-bottom:4px; }}
      .card {{ background:#fff; border-radius:12px; padding:24px;
               margin-bottom:20px; box-shadow:0 1px 4px rgba(0,0,0,0.08); }}
      .btn {{ background:#0A66C2; color:#fff; border:none; padding:10px 20px;
              border-radius:6px; cursor:pointer; font-size:14px;
              text-decoration:none; display:inline-block; margin-right:8px; }}
      .btn:hover {{ background:#004182; }}
      .btn-red {{ background:#ef4444; }}
    </style>
    </head>
    <body>
      <h1>🤖 LinkedIn AI Agent</h1>
      <p style="color:#6b7280; margin-bottom:20px;">Daily post generator powered by LangGraph + Groq</p>

      <div class="card">
        <h3 style="margin-bottom:16px;">⚡ Quick Actions</h3>
        <a href="/generate/now" class="btn">🚀 Generate &amp; Email Now</a>
        <a href="/posts" class="btn" style="background:#6b7280;">📋 View All Posts (JSON)</a>
        <a href="/docs" class="btn" style="background:#10b981;">📖 API Docs</a>
      </div>

      <div class="card">
        <h3 style="margin-bottom:16px;">📊 Recent Posts ({len(posts)} total)</h3>
        {posts_html if posts_html else '<p style="color:#9ca3af;">No posts yet. Click Generate Now!</p>'}
      </div>

      <div class="card" style="background:#f0f7ff; border:1px solid #bfdbfe;">
        <h3 style="color:#1d4ed8;">⏰ Scheduler Status</h3>
        <p style="margin-top:8px; font-size:14px; color:#3730a3;">
          Daily job runs at <strong>8:00 AM</strong> every day.<br>
          Use <strong>/generate/now</strong> to trigger manually anytime.
        </p>
      </div>
    </body></html>
    """


@app.get("/generate/now")
async def generate_now(background_tasks: BackgroundTasks):
    """Manually trigger post generation and email."""
    background_tasks.add_task(daily_job)
    return {
        "status": "started",
        "message": "Agent is running! Check your email in ~30 seconds.",
    }


@app.post("/generate/custom")
async def generate_custom(req: GenerateRequest, background_tasks: BackgroundTasks):
    """Generate a post on a custom topic."""
    async def run():
        result = run_agent(topic=req.topic)
        post_id = str(uuid.uuid4())[:8]
        save_post(post_id, result["topic"], result["post"], result["hashtags"])
        await send_post_email(
            topic=result["topic"],
            post=result["post"],
            hashtags=result["hashtags"],
            post_id=post_id,
        )
        print(f"✅ Custom post emailed! ID: {post_id}")

    background_tasks.add_task(run)
    return {"status": "started", "topic": req.topic, "message": "Check your email shortly!"}


@app.get("/action/approve", response_class=HTMLResponse)
async def approve_post(post_id: str = Query(...), token: str = Query(...)):
    """Called when user clicks Approve in email."""
    expected = os.getenv("SECRET_TOKEN", "secret123")
    if token != expected:
        raise HTTPException(status_code=403, detail="Invalid token")

    post = get_post(post_id)
    if not post:
        return _action_page("❌ Post Not Found", "This post ID doesn't exist.", "#ef4444")

    if post["status"] == "approved":
        return _action_page("✅ Already Approved", "This post was already approved.", "#10b981")

    # Post to LinkedIn
    full_text = f"{post['post']}\n\n{post['hashtags']}"
    linkedin_result = post_to_linkedin(full_text)
    update_status(post_id, "approved")

    if linkedin_result["success"]:
        msg = "Your post has been published to LinkedIn successfully! 🎉"
    else:
        msg = f"Post approved but LinkedIn auto-post failed:<br><small>{linkedin_result.get('error','')}</small><br><br>Copy the post from your email and paste it manually."

    return _action_page("✅ Post Approved!", msg, "#10b981")


@app.get("/action/delete", response_class=HTMLResponse)
async def delete_post(post_id: str = Query(...), token: str = Query(...)):
    """Called when user clicks Delete in email."""
    expected = os.getenv("SECRET_TOKEN", "secret123")
    if token != expected:
        raise HTTPException(status_code=403, detail="Invalid token")

    post = get_post(post_id)
    if not post:
        return _action_page("❌ Not Found", "This post ID doesn't exist.", "#ef4444")

    update_status(post_id, "deleted")
    return _action_page("🗑️ Post Deleted", "Post has been discarded. A new one will be generated tomorrow at 8 AM.", "#6b7280")


@app.get("/posts")
async def get_all_posts():
    return {"posts": list_posts()}


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "scheduler": scheduler.running,
        "next_run": str(scheduler.get_job("daily_linkedin_post").next_run_time) if scheduler.get_job("daily_linkedin_post") else None,
    }


# ── Helper ────────────────────────────────────────────────────────────────────

def _action_page(title: str, message: str, color: str) -> str:
    return f"""
    <!DOCTYPE html><html>
    <head><title>{title}</title>
    <style>
      body {{ font-family: -apple-system, sans-serif; background:#f0f2f5;
               display:flex; align-items:center; justify-content:center;
               min-height:100vh; margin:0; }}
      .box {{ background:#fff; border-radius:16px; padding:40px;
              text-align:center; max-width:480px; width:90%;
              box-shadow:0 4px 20px rgba(0,0,0,0.1); }}
      h1 {{ color:{color}; font-size:28px; margin-bottom:12px; }}
      p  {{ color:#6b7280; line-height:1.6; }}
      a  {{ display:inline-block; margin-top:24px; background:#0A66C2;
             color:#fff; padding:10px 24px; border-radius:8px;
             text-decoration:none; font-weight:500; }}
    </style>
    </head>
    <body>
      <div class="box">
        <h1>{title}</h1>
        <p>{message}</p>
        <a href="/">← Back to Dashboard</a>
      </div>
    </body></html>
    """
