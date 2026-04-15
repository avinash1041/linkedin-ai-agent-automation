"""
utils/linkedin_poster.py
Posts content to LinkedIn via the API (optional feature).
"""

import os
import requests


def post_to_linkedin(text: str) -> dict:
    """
    Post to LinkedIn using the LinkedIn API.
    
    SETUP STEPS:
    1. Go to https://www.linkedin.com/developers/
    2. Create an app → request 'Share on LinkedIn' permission
    3. Generate an access token
    4. Add LINKEDIN_ACCESS_TOKEN to your .env
    """
    token = os.getenv("LINKEDIN_ACCESS_TOKEN")

    if not token:
        return {"success": False, "error": "LINKEDIN_ACCESS_TOKEN not set in .env"}

    # Get your LinkedIn URN (person ID)
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    # Step 1: Get user profile URN
    profile_resp = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers=headers
    )

    if profile_resp.status_code != 200:
        return {"success": False, "error": f"Profile fetch failed: {profile_resp.text}"}

    sub = profile_resp.json().get("sub")
    author_urn = f"urn:li:person:{sub}"

    # Step 2: Create the post
    payload = {
        "author": author_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": text
                },
                "shareMediaCategory": "NONE"
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }

    post_resp = requests.post(
        "https://api.linkedin.com/v2/ugcPosts",
        headers=headers,
        json=payload
    )

    if post_resp.status_code in (200, 201):
        return {"success": True, "post_id": post_resp.headers.get("x-restli-id", "unknown")}
    else:
        return {"success": False, "error": post_resp.text}
