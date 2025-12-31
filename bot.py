# bot.py

import os
import requests
from instagrapi import Client
from dotenv import load_dotenv
import praw
from PIL import Image, ImageOps
from io import BytesIO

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
SESSION_FILE = "ig_session.json"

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

def download_image(url, filename="/tmp/temp.jpg"):
    response = requests.get(url)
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

    # Load existing session if available
    if os.path.exists(SESSION_FILE):
        try:
            cl.load_settings(SESSION_FILE)
        except Exception:
            # Corrupt or incompatible session
            os.remove(SESSION_FILE)

    # Login (instagrapi will reuse session cookies if valid)
    cl.login(INSTA_USERNAME, INSTA_PASSWORD)

    # Upload photo
    cl.photo_upload(image_path, caption)

    # Save session for future runs
    cl.dump_settings(SESSION_FILE)

def run_bot(config: dict):
    category = config.get("category")
    max_posts = config.get("max_posts", 5)
    post_id, caption, url = get_new_reddit_post(category, max_posts)
    if post_id:
        print("Selected:", caption)
        image_path = download_image(url)
        upload_to_instagram(image_path, caption)
        save_posted_id(post_id)
        print("Successfully posted to Instagram.")
    else:
        print("No new Reddit posts to upload.")

