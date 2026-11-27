from flask import Flask, request, jsonify
from scheduler import bot_scheduler
import json
import os

app = Flask(__name__)

# File to track posted Reddit post IDs
POSTED_FILE = "posted.txt"

CONFIG_FILE = 'config.json'

# Load config from file
def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}

# Save config to file
def save_config(cfg):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(cfg, f, indent=4)

def load_posted_ids():
    if not os.path.exists(POSTED_FILE):
        return []
    with open(POSTED_FILE) as f:
        return [line.strip() for line in f if line.strip()]

def save_posted_ids(ids):
    with open(POSTED_FILE, "w") as f:
        f.write("\n".join(ids))

@app.route('/start', methods=['POST'])
def start_bot():
    bot_scheduler.start()
    return jsonify({"status": "started"})

@app.route('/stop', methods=['POST'])
def stop_bot():
    bot_scheduler.stop()
    return jsonify({"status": "stopped"})

@app.route('/run-now', methods=['POST'])
def run_now():
    status = bot_scheduler.run_now()
    if status == "failed":
        return jsonify({"status": status, "message": "See /logs for details"}), 500
    if status == "already running":
        return jsonify({"status": status}), 409
    return jsonify({"status": status})

@app.route('/config', methods=['GET', 'POST'])
def config():
    if request.method == 'POST':
        cfg = request.json
        save_config(cfg)
        bot_scheduler.reload_config(cfg)
        return jsonify({"status": "config updated"})
    else:
        return jsonify(load_config())

@app.route('/status')
def status():
    return jsonify(bot_scheduler.get_status())

@app.route('/logs')
def logs():
    return jsonify(bot_scheduler.get_logs())

@app.route('/posted-ids', methods=['GET'])
def get_posted_ids():
    return jsonify(load_posted_ids())

@app.route('/posted-ids', methods=['POST'])
def update_posted_ids():
    ids = request.json.get("ids", [])
    save_posted_ids(ids)
    return jsonify({"status": "updated", "count": len(ids)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
