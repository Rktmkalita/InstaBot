"""Utility script to encode ig_session.json to a Base64 string.
Copy the printed output and add it as IG_SESSION_B64 in Render's Environment Variables.
"""
import base64
import os
import sys

SESSION_FILE = os.getenv("IG_SESSION_FILE", "ig_session.json")

def main():
    if not os.path.exists(SESSION_FILE):
        print(f"Error: {SESSION_FILE} not found. Run ig_login_once.py first.", file=sys.stderr)
        sys.exit(1)

    with open(SESSION_FILE, "rb") as f:
        data = f.read()

    b64_str = base64.b64encode(data).decode("utf-8")
    print("\n--- COPY THE BASE64 STRING BELOW FOR RENDER ENV VAR (IG_SESSION_B64) ---\n")
    print(b64_str)
    print("\n------------------------------------------------------------------------\n")

if __name__ == "__main__":
    main()
