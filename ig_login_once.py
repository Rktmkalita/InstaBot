from instagrapi import Client
from dotenv import load_dotenv
import os

load_dotenv()
load_dotenv("InstaBot.env")

INSTA_USERNAME = os.getenv("INSTA_USERNAME")
INSTA_PASSWORD = os.getenv("INSTA_PASSWORD")

SESSION_FILE = os.getenv("IG_SESSION_FILE", "ig_session.json")

if not INSTA_USERNAME or not INSTA_PASSWORD:
    raise ValueError("Set INSTA_USERNAME and INSTA_PASSWORD in .env or InstaBot.env")

cl = Client()
cl.login(INSTA_USERNAME, INSTA_PASSWORD)

cl.dump_settings(SESSION_FILE)

print("Session saved to", SESSION_FILE)
