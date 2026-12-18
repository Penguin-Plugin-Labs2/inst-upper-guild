import os
import json
import time
import requests

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
CHANNEL_ID = os.getenv("DISCORD_CHANNEL_ID")
MESSAGE_ID = os.getenv("DISCORD_MESSAGE_ID", "")  # 未設定でも動くようにする

def load_plugins():
    if os.path.exists("plugins.json"):
        with open("plugins.json", "r", encoding="utf-8") as f:
            return json.load(f) if os.path.getsize("plugins.json") > 0 else []
    return []

def fetch_wp_install_count(slug):
    url = f"https://api.wordpress.org/plugins/info/1.2/?action=plugin_information&request[slug]={slug}&request[fields][active_installs]=1"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return int(data.get("active_installs", 0))
    except Exception as e:
        print(f"Error fetching data for {slug}: {e}")
    return 0

def post_or_update_dashboard(content):
    headers = {
        "Authorization": f"Bot {DISCORD_BOT_TOKEN.strip()}",
        "Content-Type": "application/json"
    }
    
    # メッセージIDが空、あるいは未設定の場合は「新規投稿 (POST)」する
    if not MESSAGE_ID or MESSAGE_ID.strip() == "":
        print("No MESSAGE_ID found. Creating a new dashboard message...")
        url = f"https://discord.com/api/v10/channels/{CHANNEL_ID.strip()}/messages"
        payload = {"content": content}
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code in [200, 201]:
            data = response.json()
            new_msg_id = data.get("id")
            print(f"🎉 Successfully created new dashboard message!")
            print(f"👉 COPY THIS MESSAGE ID FOR GITHUB SECRETS: {new_msg_id}")
        else:
            print(f"❌ Failed to create message: HTTP {response.status_code}")
            print(f"Response details: {response.text}")
    else:
        # 既存のIDがある場合は「編集 (PATCH)」する
        print(f"Updating existing message ID: {MESSAGE_ID}")
        url = f"https://discord.com/api/v10/channels/{CHANNEL_ID.strip()}/messages/{MESSAGE_ID.strip()}"
        payload = {"content": content}
        response = requests.patch(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            print("✅ Successfully updated Discord dashboard message.")
        else:
            print(f"❌ Failed to update Discord message: HTTP {response.status_code}")
            print(f"Response details: {response.text}")

if __name__ == "__main__":
    if not DISCORD_BOT_TOKEN or not CHANNEL_ID:
        print("❌ Missing DISCORD_BOT_TOKEN or DISCORD_CHANNEL_ID!")
        exit(1)

    plugins = load_plugins()
    
    # ダッシュボードのテキストを組み立て
    dashboard_text = "📊 **Guild Plugin Dashboard**\n*(Automated via GitHub Actions)*\n\n"
    
    if not plugins:
        dashboard_text += "No plugins registered yet."
    else:
        for idx, p in enumerate(plugins, 1):
            slug = p.get("slug")
            author = p.get("author", "Unknown")
            target = p.get("target_installs", 100)
            
            installs = fetch_wp_install_count(slug)
            percent = int((installs / target) * 100) if target > 0 else 0
            
            # 直リンクを廃止し、ワンタップコピー可能なコードブロック表記に修正
            dashboard_text += f"{idx}. `{slug}` (by {author})\n"
            dashboard_text += f" └ Active installations: `{installs} / {target}` ({percent}%)\n\n"
            
    # タイムスタンプを追加する処理
    now_timestamp = int(time.time())
    dashboard_text += f"---\n🕒 Last Updated: <t:{now_timestamp}:F>"
    
    post_or_update_dashboard(dashboard_text)
