"""
utils/email_sender.py
Sends HTML email with Approve and Delete buttons.
"""

import aiosmtplib
import os
import uuid
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime


def build_email_html(topic: str, post: str, hashtags: str, post_id: str) -> str:
    base_url = os.getenv("APP_BASE_URL", "http://localhost:8000")
    token = os.getenv("SECRET_TOKEN", "secret123")
    date_str = datetime.now().strftime("%B %d, %Y")

    approve_url = f"{base_url}/action/approve?post_id={post_id}&token={token}"
    delete_url  = f"{base_url}/action/delete?post_id={post_id}&token={token}"

    # Escape post for HTML display
    post_html = post.replace("\n", "<br>")

    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: #f0f2f5; padding: 24px; }}
    .card {{ background: #ffffff; border-radius: 12px; max-width: 640px;
             margin: 0 auto; overflow: hidden;
             box-shadow: 0 2px 12px rgba(0,0,0,0.08); }}
    .header {{ background: #0A66C2; padding: 24px 28px; }}
    .header h1 {{ color: #fff; font-size: 20px; font-weight: 600; }}
    .header p  {{ color: #cce0ff; font-size: 13px; margin-top: 4px; }}
    .badge {{ display: inline-block; background: rgba(255,255,255,0.2);
              color: #fff; font-size: 11px; padding: 3px 10px;
              border-radius: 20px; margin-top: 8px; }}
    .body {{ padding: 28px; }}
    .label {{ font-size: 11px; font-weight: 600; color: #666;
              letter-spacing: 0.8px; text-transform: uppercase; margin-bottom: 6px; }}
    .topic-box {{ background: #f0f7ff; border-left: 3px solid #0A66C2;
                  padding: 10px 14px; border-radius: 0 6px 6px 0;
                  color: #0A66C2; font-weight: 500; font-size: 14px; margin-bottom: 22px; }}
    .post-box {{ background: #fafafa; border: 1px solid #e8e8e8;
                 border-radius: 8px; padding: 18px 20px;
                 font-size: 14px; line-height: 1.7; color: #1a1a1a;
                 white-space: pre-wrap; margin-bottom: 16px; }}
    .hashtags {{ font-size: 13px; color: #0A66C2; margin-bottom: 24px;
                 line-height: 1.6; }}
    .divider {{ border: none; border-top: 1px solid #eee; margin: 20px 0; }}
    .actions {{ display: flex; gap: 12px; margin-top: 4px; }}
    .btn {{ flex: 1; padding: 14px; border: none; border-radius: 8px;
            font-size: 15px; font-weight: 600; cursor: pointer;
            text-decoration: none; text-align: center; display: block; }}
    .btn-approve {{ background: #0A66C2; color: #ffffff; }}
    .btn-approve:hover {{ background: #004182; }}
    .btn-delete  {{ background: #fff0f0; color: #cc0000;
                    border: 1px solid #ffcccc; }}
    .btn-delete:hover {{ background: #ffe0e0; }}
    .footer {{ background: #f7f7f7; padding: 16px 28px;
               font-size: 12px; color: #999; text-align: center;
               border-top: 1px solid #eee; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="header">
      <h1>📝 Daily LinkedIn Post Ready</h1>
      <p>{date_str}</p>
      <span class="badge">AI Generated · llama-3.3-70b</span>
    </div>

    <div class="body">
      <p class="label">Today's Topic</p>
      <div class="topic-box">{topic}</div>

      <p class="label">Post Preview</p>
      <div class="post-box">{post_html}</div>

      <p class="label">Hashtags</p>
      <div class="hashtags">{hashtags}</div>

      <hr class="divider">

      <p class="label">Your Action</p>
      <div class="actions">
        <a href="{approve_url}" class="btn btn-approve">✅ Approve &amp; Post to LinkedIn</a>
        <a href="{delete_url}"  class="btn btn-delete">🗑️ Delete — Skip Today</a>
      </div>
    </div>

    <div class="footer">
      Post ID: {post_id} &nbsp;|&nbsp; LinkedIn AI Agent &nbsp;|&nbsp; Auto-generated at 8:00 AM
    </div>
  </div>
</body>
</html>
"""


async def send_post_email(topic: str, post: str, hashtags: str, post_id: str) -> bool:
    """Send the email with approve/delete buttons."""
    sender   = os.getenv("GMAIL_SENDER")
    password = os.getenv("GMAIL_APP_PASSWORD")
    receiver = os.getenv("YOUR_EMAIL")

    if not all([sender, password, receiver]):
        print("❌ Email credentials missing in .env")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🤖 LinkedIn Post Ready — {datetime.now().strftime('%b %d')} | Review Now"
    msg["From"]    = f"LinkedIn AI Agent <{sender}>"
    msg["To"]      = receiver

    html_content = build_email_html(topic, post, hashtags, post_id)
    msg.attach(MIMEText(html_content, "html"))

    try:
        await aiosmtplib.send(
            msg,
            hostname="smtp.gmail.com",
            port=587,
            start_tls=True,
            username=sender,
            password=password,
        )
        print(f"✅ Email sent to {receiver}")
        return True
    except Exception as e:
        print(f"❌ Email failed: {e}")
        return False
