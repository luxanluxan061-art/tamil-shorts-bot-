import os, json, time, requests

with open("video_info.json", "r", encoding="utf-8") as f:
    info = json.load(f)

raw_host = "raw" + "." + "githubusercontent" + "." + "com"
video_url = f"https://{raw_host}/luxanluxan061-art/tamil-shorts-bot-/main/tamil_short.mp4?t={int(time.time())}"

with open("tamil_short.mp4", "rb") as vf:
    requests.post(
        os.environ["MAKE_WEBHOOK_URL"],
        data={"title": info["title"], "description": info["description"], "video_url": video_url},
        files={"video": ("tamil_short.mp4", vf, "video/mp4")},
        timeout=60
    )

