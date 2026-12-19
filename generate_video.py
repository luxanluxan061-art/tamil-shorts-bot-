import os, json, asyncio, random, time, requests
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")
WEBHOOK_URL = os.environ.get("MAKE_WEBHOOK_URL", "")

TOPICS = [
    "அன்றாட அறிவியல் ரகசியங்கள் (உதாரணம்: காகத்திற்கு ஏன் கரண்ட் ஷாக் அடிப்பதில்லை, விமானம் எப்படி பறக்கிறது)",
    "மனித மூளை மற்றும் உளவியல் ரகசியங்கள் (ஏன் நாம் கனவு காண்கிறோம், ஆழ்மனதின் சக்தி)",
    "வரலாறு மற்றும் விண்வெளி அதிசயங்கள் (கருந்துளை, பிரமிடுகளின் ரகசியம்)"
]

def generate_script():
    chosen_topic = random.choice(TOPICS)
    prompt = f"""
    தலைப்பு: {chosen_topic}
    YouTube Shorts மற்றும் Facebook Reels-க்காக 40 வினாடிகள் பேசக்கூடிய மிக சுவாரசியமான கதைசொல்லல் ஸ்கிரிப்ட் எழுது.
    முக்கிய விதிகள்:
    1. 'tamil_voice': இயல்பான 'பேச்சுத் தமிழில்' (Spoken Tamil) இருக்க வேண்டும்.
    2. 'english_caption': அந்தத் தமிழ் வரியின் சுருக்கமான ஆங்கில மொழிபெயர்ப்பு.
    3. 'description': YouTube மற்றும் Facebook-க்கான 3 வரி தமிழ் & ஆங்கில விளக்கம் + #Shorts #TamilFacts #Reels ஹேஷ்டேக்குகள்.
    4. பதிலை கீழ்க்கண்ட JSON வடிவத்தில் மட்டுமே தா:
    {{
      "title": "சுவாரசியமான தமிழ் தலைப்பு #Shorts #TamilFacts",
      "description": "வீடியோ பற்றிய முழுமையான விளக்கம் மற்றும் ஹேஷ்டேக்குகள்",
      "scenes": [
        {{"tamil_voice": "முதல் காட்சி பேச்சுத் தமிழ்", "english_caption": "Short English caption", "video_keyword": "science technology"}},
        {{"tamil_voice": "இரண்டாம் காட்சி பேச்சுத் தமிழ்", "english_caption": "Short English caption", "video_keyword": "universe stars"}},
        {{"tamil_voice": "மூன்றாம் காட்சி பேச்சுத் தமிழ்", "english_caption": "Short English caption", "video_keyword": "energy light"}},
        {{"tamil_voice": "நான்காம் காட்சி பேச்சுத் தமிழ்", "english_caption": "Short English caption", "video_keyword": "earth nature"}}
      ]
    }}
    """
    for model_name in ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.0-flash"]:
        for _ in range(2):
            try:
                res = client.models.generate_content(model=model_name, contents=prompt)
                text = res.text.strip().replace("```json", "").replace("```", "").strip()
                return json.loads(text)
            except Exception:
                time.sleep(3)
    return {
        "title": "கரண்ட் கம்பியில உட்காரும் காக்காவுக்கு ஏன் ஷாக் அடிக்கல? #Shorts #TamilScience",
        "description": "கரண்ட் கம்பியில் உட்காரும் காகத்திற்கு ஏன் மின்சாரம் தாக்குவதில்லை? அறிவியல் பின்னணி! #Shorts #TamilScience #Reels",
        "scenes": [
            {"tamil_voice": "நம்ம தெருவுல இருக்கிற கரண்ட் கம்பியில ஆயிரக்கணக்கான வோல்ட் மின்சாரம் ஓடிக்கிட்டு இருக்கு.", "english_caption": "Thousands of volts flow through power lines", "video_keyword": "power lines"},
            {"tamil_voice": "ஆனா அதே கம்பியில உட்கார்ந்திருக்கிற காக்காவுக்கு மட்டும் ஏன் ஷாக் அடிக்கல?", "english_caption": "Why does a crow never get shocked?", "video_keyword": "bird wire"},
            {"tamil_voice": "ஒரே கம்பியில ரெண்டு காலையும் வைக்கும்போது வோல்டேஜ் வித்தியாசம் இருக்காது.", "english_caption": "Zero voltage difference keeps it safe", "video_keyword": "electricity sparks"},
            {"tamil_voice": "ஆனா பக்கத்து கம்பியில இறக்கை பட்டா சர்க்யூட் கம்ப்ளீட் ஆகி ஷாக் அடிச்சிடும்!", "english_caption": "Touching another wire completes the circuit", "video_keyword": "lightning storm"}
        ]
    }

async def make_voice(text, filename):
    communicate = edge_tts.Communicate(text, "ta-IN-ValluvarNeural", rate="+6%", pitch="-2Hz")
    await communicate.save(filename)

def get_pixabay_video(keyword, idx, duration):
    host = "pixabay.com"
    url = f"https://{host}/api/videos/?key={PIXABAY_KEY}&q={requests.utils.quote(keyword)}&per_page=5"
    r = requests.get(url, timeout=20).json()
    hits = r.get("hits", [])
    vid_path = f"bg_{idx}.mp4"
    if hits:
        videos = random.choice(hits)["videos"]
        link = videos.get("medium", {}).get("url") or videos.get("small", {}).get("url")
        v_data = requests.get(link, timeout=40).content
        with open(vid_path, "wb") as f:
            f.write(v_data)
        clip = VideoFileClip(vid_path).without_audio()
        if clip.duration < duration:
            clip = clip.loop(duration=duration)
        else:
            clip = clip.subclip(0, duration)
        w, h = clip.size
        target_w = int(h * 9 / 16)
        if w > target_w:
            clip = clip.crop(x_center=w/2, width=target_w)
        return clip.resize((720, 1280))
    return None

def make_english_caption(eng_text, duration, idx):
    img = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(font_path, 42) if os.path.exists(font_path) else ImageFont.load_default()

    words = eng_text.split()
    lines, current = [], ""
    for w in words:
        if len(current + " " + w) <= 22:
            current = (current + " " + w).strip()
        else:
            lines.append(current)
            current = w
    if current:
        lines.append(current)

    y = 980
    for i, line in enumerate(lines[:3]):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_w = bbox[2] - bbox[0]
        x = (720 - text_w) // 2
        color = (255, 220, 0, 255) if i == 0 else (255, 255, 255, 255)
        draw.text((x+3, y+3), line, font=font, fill=(0, 0, 0, 230))
        draw.text((x, y), line, font=font, fill=color)
        y += 55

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

    if WEBHOOK_URL:
        video_url = ""
        try:
            lhost = "litterbox.catbox.moe"
            with open("tamil_short.mp4", "rb") as uf:
                r1 = requests.post(
                    f"https://{lhost}/resources/internals/api.php",
                    data={"reqtype": "fileupload", "time": "24h"},
                    files={"fileToUpload": ("tamil_short.mp4", uf, "video/mp4")},
                    timeout=60
                )
                if r1.status_code == 200 and r1.text.startswith("https://"):
                    video_url = r1.text.strip()
        except Exception:
            pass

        if not video_url:
            try:
                thost = "tmpfiles.org"
                with open("tamil_short.mp4", "rb") as uf:
                    r2 = requests.post(f"https://{thost}/api/v1/upload", files={"file": uf}, timeout=40).json()
                    raw = r2.get("data", {}).get("url", "")
                    if raw:
                        video_url = raw.replace("tmpfiles.org/", "tmpfiles.org/dl/")
            except Exception:
                pass

        with open("tamil_short.mp4", "rb") as vf:
            requests.post(
                WEBHOOK_URL,
                data={"title": data["title"], "description": data["description"], "video_url": video_url},
                files={"video": ("tamil_short.mp4", vf, "video/mp4")},
                timeout=60
            )

if __name__ == "__main__":
    asyncio.run(build_video())
