import os, json, asyncio, random, time, requests
import xml.etree.ElementTree as ET
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")

def get_live_trending_topic():
    trends = []
    t_host = "trends." + "google." + "com"
    for geo in ["IN", "US"]:
        try:
            r = requests.get("https://" + t_host + "/trending/rss", params={"geo": geo}, timeout=15)
            root = ET.fromstring(r.content)
            for item in root.findall(".//item/title")[:10]:
                if item.text:
                    trends.append(item.text.strip())
        except Exception:
            pass
    if trends:
        return random.choice(trends)
    themes = [
        "மனித மூளையின் ஆச்சரியமான உளவியல் ரகசியம்",
        "விண்வெளி மற்றும் அறிவியல் அதிசயம்",
        "வரலாற்றில் மறைக்கப்பட்ட மர்ம உண்மை",
        "செயற்கை நுண்ணறிவு மற்றும் எதிர்கால தொழில்நுட்பம்"
    ]
    return f"{random.choice(themes)} #{random.randint(100,999)}"

def generate_script():
    trending_topic = get_live_trending_topic()
    prompt = f"""
    Topic: {trending_topic} (ID: {random.randint(1000,9999)})
    Write an engaging 35-second storytelling script for YouTube Shorts & Facebook Reels.
    Rules:
    1. 'tamil_voice': Natural everyday spoken Tamil (பேச்சுத் தமிழ்), short clear sentences.
    2. 'english_caption': Short English translation of that Tamil line.
    3. 'description': 3-line Tamil & English description + #Shorts #Trending #TamilFacts #Reels
    4. Return ONLY valid JSON in this exact format:
    {{
      "title": "Catchy Tamil Title #Shorts #Trending",
      "description": "Full description with hashtags",
      "scenes": [
        {{"tamil_voice": "முதல் காட்சி பேச்சுத் தமிழ்", "english_caption": "Short English caption", "video_keyword": "technology"}},
        {{"tamil_voice": "இரண்டாம் காட்சி பேச்சுத் தமிழ்", "english_caption": "Short English caption", "video_keyword": "science"}},
        {{"tamil_voice": "மூன்றாம் காட்சி பேச்சுத் தமிழ்", "english_caption": "Short English caption", "video_keyword": "universe"}},
        {{"tamil_voice": "நான்காம் காட்சி பேச்சுத் தமிழ்", "english_caption": "Short English caption", "video_keyword": "nature"}}
      ]
    }}
    """
    # 1. Try Free Unlimited AI first (Zero quota limits)
    p_ai = "text." + "pollinations." + "ai"
    for _ in range(2):
        try:
            r = requests.post(
                "https://" + p_ai + "/",
                json={"messages": [{"role": "user", "content": prompt}], "model": "openai", "jsonMode": True},
                timeout=35
            )
            if r.status_code == 200:
                txt = r.text.strip().replace("```json", "").replace("```", "").strip()
                data = json.loads(txt)
                if "scenes" in data and len(data["scenes"]) >= 3:
                    return data
        except Exception:
            time.sleep(2)

    # 2. Fallback to Gemini API
    if GEMINI_KEY:
        client = genai.Client(api_key=GEMINI_KEY)
        for model_name in ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]:
            try:
                res = client.models.generate_content(model=model_name, contents=prompt)
                txt = res.text.strip().replace("```json", "").replace("```", "").strip()
                return json.loads(txt)
            except Exception:
                time.sleep(2)

    raise RuntimeError("All AI endpoints temporarily busy")

async def make_voice(text, filename):
    communicate = edge_tts.Communicate(text, "ta-IN-ValluvarNeural", rate="+3%", pitch="-1Hz")
    await communicate.save(filename)

def get_pixabay_video(keyword, idx, duration):
    px_host = "pixabay." + "com"
    headers = {"User-Agent": "Mozilla/5.0"}
    for q_word in [keyword, "nature", "abstract", "ocean"]:
        try:
            r = requests.get(
                "https://" + px_host + "/api/videos/",
                params={"key": PIXABAY_KEY, "q": q_word, "per_page": 10},
                headers=headers,
                timeout=20
            )
            if r.status_code == 200 and r.text.strip().startswith("{"):
                hits = r.json().get("hits", [])
                if hits:
                    random.shuffle(hits)
                    for item in hits:
                        videos = item.get("videos", {})
                        link = videos.get("medium", {}).get("url") or videos.get("small", {}).get("url")
                        if link:
                            vid_path = f"bg_{idx}.mp4"
                            with open(vid_path, "wb") as f:
                                f.write(requests.get(link, timeout=40).content)
                            clip = VideoFileClip(vid_path).without_audio()
                            if clip.duration < duration:
                                clip = clip.loop(duration=duration)
                            else:
                                clip = clip.subclip(0, duration)
                            w, h = clip.size
                            target_w = int(h * 9 / 16)
                            if w > target_w:
                                clip = clip.crop(x_center=w / 2, width=target_w)
                            return clip.resize((720, 1280))
        except Exception:
            time.sleep(1)
    raise RuntimeError("No Pixabay video fetched")

def make_english_caption(eng_text, duration, idx):
    img = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(font_path, 40) if os.path.exists(font_path) else ImageFont.load_default()

    words = eng_text.split()
    lines, current = [], ""
    for w in words:
        if len(current + " " + w) <= 24:
            current = (current + " " + w).strip()
        else:
            lines.append(current)
            current = w
    if current:
        lines.append(current)

    y = 960
    for i, line in enumerate(lines[:3]):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_w = bbox[2] - bbox[0]
        x = (720 - text_w) // 2
        color = (255, 220, 0, 255) if i == 0 else (255, 255, 255, 255)
        draw.text((x+3, y+3), line, font=font, fill=(0, 0, 0, 230))
        draw.text((x, y), line, font=font, fill=color)
        y += 52

    cap_path = f"cap_{idx}.png"
    img.save(cap_path)
    return ImageClip(cap_path).set_duration(duration)

async def build_video():
    data = generate_script()
    clips = []
    for i, scene in enumerate(data["scenes"]):
        audio_file = f"voice_{i}.mp3"
        await make_voice(scene["tamil_voice"], audio_file)
        audio_clip = AudioFileClip(audio_file)
        dur = audio_clip.duration + 0.25

        bg_clip = get_pixabay_video(scene["video_keyword"], i, dur)
        cap_clip = make_english_caption(scene["english_caption"], dur, i)
        final_scene = CompositeVideoClip([bg_clip, cap_clip]).set_audio(audio_clip)
        clips.append(final_scene)

    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile("tamil_short.mp4", fps=24, codec="libx264", audio_codec="aac", preset="fast", ffmpeg_params=["-crf", "28"])

    with open("video_info.json", "w", encoding="utf-8") as f:
        json.dump({"title": data["title"], "description": data["description"]}, f, ensure_ascii=False)

if __name__ == "__main__":
    asyncio.run(build_video())
