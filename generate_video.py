import os, json, asyncio, random, time, requests
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")

TOPICS = [
    "உளவியல் மற்றும் மனித மனம் பற்றிய ஆச்சரியமான உண்மைகள்",
    "வரலாற்றில் மறைக்கப்பட்ட மர்மங்கள் மற்றும் அறிவியல் அதிசயங்கள்",
    "செயற்கை நுண்ணறிவு மற்றும் எதிர்காலத் தொழில்நுட்ப மாற்றங்கள்"
]

def generate_script():
    chosen_topic = random.choice(TOPICS)
    prompt = f"""
    தலைப்பு: {chosen_topic}
    YouTube Shorts-க்காக 35 வினாடிகள் பேசக்கூடிய மிக இயல்பான, அறிவார்ந்த தமிழ் ஸ்கிரிப்ட் எழுது.
    முக்கிய விதிகள்:
    1. ஆங்கில எழுத்துக்களை (A-Z) முற்றிலும் தவிர்க்கவும்! ஆங்கில வார்த்தைகளைத் தமிழ் எழுத்துக்களிலேயே எழுதவும் (உதாரணம்: AI என்பதை ஏ.ஐ என்றும், ChatGPT என்பதை சாட் ஜிபிடி என்றும் எழுதவும்).
    2. மிகைப்படுத்திய வார்த்தைகள் வேண்டாம்; உண்மையான, சுவாரசியமான தகவலைத் தெளிவான தமிழில் சொல்லவும்.
    3. பதிலை கீழ்க்கண்ட JSON வடிவத்தில் மட்டுமே தா:
    {{
      "title": "சுவாரசியமான தமிழ் தலைப்பு #Shorts #TamilFacts",
      "scenes": [
        {{"tamil_text": "முதல் காட்சிக்கான 2 தமிழ் வரிகள்", "video_keyword": "brain technology"}},
        {{"tamil_text": "இரண்டாம் காட்சிக்கான 2 தமிழ் வரிகள்", "video_keyword": "universe stars"}},
        {{"tamil_text": "மூன்றாம் காட்சிக்கான 2 தமிழ் வரிகள்", "video_keyword": "futuristic city"}},
        {{"tamil_text": "நான்காம் காட்சிக்கான 2 தமிழ் வரிகள்", "video_keyword": "sunrise nature"}}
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
        "title": "மனித மூளையின் ஆச்சரியமான ரகசியங்கள்! #Shorts #TamilFacts",
        "scenes": [
            {"tamil_text": "நம் மூளை ஒரு நாளைக்கு அறுபதாயிரம் எண்ணங்களை உருவாக்குகிறது என்பது உங்களுக்குத் தெரியுமா?", "video_keyword": "abstract network"},
            {"tamil_text": "அதில் பெரும்பாலான எண்ணங்கள் கடந்த காலத்தைப் பற்றியதாகவே இருக்கின்றன.", "video_keyword": "thinking night"},
            {"tamil_text": "தினமும் ஐந்து நிமிடம் அமைதியாக மூச்சுப் பயிற்சி செய்தால் மூளையின் செயல்திறன் அதிகரிக்கும்.", "video_keyword": "sunrise mountains"},
            {"tamil_text": "இது போன்ற பயனுள்ள தகவல்களுக்கு நம்மோடு இணைந்திருங்கள்!", "video_keyword": "galaxy stars"}
        ]
    }

async def make_voice(text, filename):
    communicate = edge_tts.Communicate(text, "ta-LK-SaranyaNeural", rate="-2%")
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

def make_caption_overlay(tamil_text, duration, idx):
    img = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(30, 860), (690, 1130)], fill=(0, 0, 0, 180))

    font_path = "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf"
    font = ImageFont.truetype(font_path, 34) if os.path.exists(font_path) else ImageFont.load_default()

    words = tamil_text.split()
    lines, current = [], ""
    for w in words:
        if len(current + " " + w) <= 25:
            current = (current + " " + w).strip()
        else:
            lines.append(current)
            current = w
    if current:
        lines.append(current)

    y = 890
    for line in lines[:4]:
        draw.text((55, y), line, font=font, fill=(255, 255, 255, 255))
        y += 52

    cap_path = f"cap_{idx}.png"
    img.save(cap_path)
    return ImageClip(cap_path).set_duration(duration)

async def build_video():
    data = generate_script()
    clips = []
    for i, scene in enumerate(data["scenes"]):
        audio_file = f"voice_{i}.mp3"
        await make_voice(scene["tamil_text"], audio_file)
        audio_clip = AudioFileClip(audio_file)
        dur = audio_clip.duration + 0.3

        bg_clip = get_pixabay_video(scene["video_keyword"], i, dur)
        cap_clip = make_caption_overlay(scene["tamil_text"], dur, i)
        final_scene = CompositeVideoClip([bg_clip, cap_clip]).set_audio(audio_clip)
        clips.append(final_scene)

    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile("tamil_short.mp4", fps=24, codec="libx264", audio_codec="aac")
    with open("video_info.json", "w", encoding="utf-8") as f:
        json.dump({"title": data["title"]}, f, ensure_ascii=False)

if __name__ == "__main__":
    asyncio.run(build_video())
