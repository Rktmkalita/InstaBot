# bot.py

import os
import json
import base64
import requests
from instagrapi import Client
from dotenv import load_dotenv
import praw
from PIL import Image, ImageOps
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

load_dotenv()

# Instagram credentials from .env
INSTA_USERNAME = os.getenv("INSTA_USERNAME")
INSTA_PASSWORD = os.getenv("INSTA_PASSWORD")

# Reddit credentials from .env
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT")

# File to track posted Reddit post IDs
POSTED_FILE = "posted.txt"

# File to store Instagram session
SESSION_FILE = os.getenv("IG_SESSION_FILE", "ig_session.json")

def find_session_file():
    candidates = [
        os.getenv("IG_SESSION_FILE"),
        "/etc/secrets/ig_session.json",
        "/etc/secrets/session.json",
        "ig_session.json",
        os.path.join(os.path.dirname(__file__), "ig_session.json"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None

# Load posted Reddit IDs
def load_posted_ids():
    if not os.path.exists(POSTED_FILE):
        return set()
    with open(POSTED_FILE, "r") as f:
        return set(line.strip() for line in f)

def save_posted_id(post_id):
    with open(POSTED_FILE, "a") as f:
        f.write(post_id + "\n")

# Initialize Reddit client
reddit = praw.Reddit(
    client_id=REDDIT_CLIENT_ID,
    client_secret=REDDIT_CLIENT_SECRET,
    user_agent=REDDIT_USER_AGENT,
)

def get_new_reddit_post(subreddit="animemes", limit=10):
    # Hashtags to append
    hashtags = f"#{subreddit} #funny #memes #lol #ai #meme #anime #animememes #animefunny #animehumor #animejokes #animelaughs #animefunnies #animememe #animememesdaily #animememesfunny #animememeslol #animememescollection"
    disclaimer = "Disclaimer: This post is not mine and taken from reddit. I just found it funny and wanted to share it. If you are the owner of this post and want me to take it down, please let me know."
    posted_ids = load_posted_ids()
    for submission in reddit.subreddit(subreddit).hot(limit=limit):
        if submission.id in posted_ids:
            continue
        if submission.stickied:
            continue
        if submission.url.endswith((".jpg", ".jpeg", ".png")):
            caption = f"{submission.title}\n\nFollow for more memes! 😂 {hashtags} \n\n{disclaimer}"
            return submission.id, caption, submission.url
    return None, None, None

def download_image(url, filename):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    img = Image.open(BytesIO(response.content)).convert("RGB")

    # Instagram allowed aspect ratios
    min_ratio = 1.0 / 1.91  # landscape (width:height)
    max_ratio = 5.0 / 4.0   # portrait (width:height)

    w, h = img.size
    ratio = w / h

    if ratio < min_ratio:  
        # Too tall → pad sides
        new_w = int(h * min_ratio)
        result = Image.new("RGB", (new_w, h), (255, 255, 255))
        result.paste(img, ((new_w - w) // 2, 0))
    elif ratio > max_ratio:  
        # Too wide → pad top/bottom
        new_h = int(w / max_ratio)
        result = Image.new("RGB", (w, new_h), (255, 255, 255))
        result.paste(img, (0, (new_h - h) // 2))
    else:
        result = img  # Already good

    result.save(filename, "JPEG", quality=95)
    return filename

def upload_to_instagram(image_path, caption):
    cl = Client()

    # Optional proxy support for cloud hosting
    proxy = os.getenv("IG_PROXY")
    if proxy:
        cl.set_proxy(proxy)

    session_loaded = False
    session_b64 = os.getenv("IG_SESSION_B64")
    session_data = os.getenv("IG_SESSION_DATA")

    session_file = find_session_file()

    if session_b64:
        try:
            raw_json = base64.b64decode(session_b64.strip()).decode("utf-8")
            cl.set_settings(json.loads(raw_json))
            session_loaded = True
            print("Loaded Instagram session from IG_SESSION_B64.")
        except Exception as e:
            print(f"Warning: Failed to load IG_SESSION_B64: {e}")
    elif session_data:
        try:
            cl.set_settings(json.loads(session_data.strip()))
            session_loaded = True
            print("Loaded Instagram session from IG_SESSION_DATA.")
        except Exception as e:
            print(f"Warning: Failed to load IG_SESSION_DATA: {e}")
    elif session_file:
        try:
            cl.load_settings(session_file)
            session_loaded = True
            print(f"Loaded Instagram session from file: {session_file}.")
        except Exception as e:
            print(f"Warning: Failed to load session file {session_file}: {e}")
            if not session_file.startswith("/etc/secrets"):
                try:
                    os.remove(session_file)
                except OSError:
                    pass

    is_logged_in = False
    if session_loaded and cl.user_id:
        try:
            cl.account_info()
            is_logged_in = True
            print("Reused active Instagram session successfully.")
        except Exception as e:
            print(f"Session verification failed: {e}. Attempting login...")

    if not is_logged_in:
        if not INSTA_USERNAME or not INSTA_PASSWORD:
            raise ValueError(
                "Instagram session is not provided/expired, and INSTA_USERNAME/INSTA_PASSWORD are not set."
            )

        try:
            if not cl.login(INSTA_USERNAME, INSTA_PASSWORD) or not cl.user_id:
                raise RuntimeError("Instagram login did not return an authenticated user ID")
        except Exception as exc:
            err_msg = str(exc)
            if "int() argument must be a string" in err_msg or "password encryption key" in err_msg:
                raise RuntimeError(
                    "Instagram blocked password login from Render's cloud IP (missing encryption key). "
                    "To fix this, export your local session (ig_session.json) as IG_SESSION_B64 "
                    "in Render Environment Variables."
                ) from exc
            raise

    # Persist updated session to writable path if available
    dump_target = "/tmp/ig_session.json" if (session_file and session_file.startswith("/etc/secrets")) else (session_file or "ig_session.json")
    try:
        cl.dump_settings(dump_target)
    except Exception:
        pass

    cl.photo_upload(image_path, caption)

def run_bot(config: dict):
    category = config.get("category") or "animememes"
    max_posts = config.get("max_posts")
    if max_posts is None:
        max_posts = 5
    if type(max_posts) is not int or max_posts < 1:
        raise ValueError("max_posts must be a positive integer")
    post_id, caption, url = get_new_reddit_post(category, max_posts)
    if post_id:
        print("Selected:", caption)
        with TemporaryDirectory() as directory:
            image_path = download_image(url, Path(directory) / "temp.jpg")
            upload_to_instagram(image_path, caption)
            save_posted_id(post_id)
        print("Successfully posted to Instagram.")
        return post_id
    else:
        print("No new Reddit posts to upload.")

