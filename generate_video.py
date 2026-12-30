import os, json, asyncio, random, time, requests
import xml.etree.ElementTree as ET
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")

STORIES = [
    {
        "title": "விமானம் பறக்கும்போது கதவைத் திறக்க முடியுமா? #Shorts #TamilFacts",
        "description": "35,000 அடி உயரத்தில் விமானம் பறக்கும்போது கதவைத் திறக்க முடியுமா? #Shorts #TamilFacts #Reels",
        "scenes": [
            {"tamil_voice": "விமானம் முப்பத்தஞ்சாயிரம் அடி உயரத்துல பறக்கும்போது கதவைத் திறந்தா என்ன ஆகும் தெரியுமா?", "english_caption": "What if someone opens a plane door mid-flight?", "video_keyword": "airplane sky"},
            {"tamil_voice": "உண்மை என்னன்னா உலகத்துல இருக்கிற யாராலயும் அந்தக் கதவைத் திறக்கவே முடியாது!", "english_caption": "Nobody on Earth can open that door mid-air", "video_keyword": "clouds flight"},
            {"tamil_voice": "ஏன்னா விமானத்துக்குள்ள இருக்கிற காற்றழுத்தம் கதவை மிக அழுத்தமா மூடி வச்சிருக்கும்.", "english_caption": "Cabin air pressure seals the door tightly shut", "video_keyword": "wind storm"},
            {"tamil_voice": "இது போன்ற அறிவியல் உண்மைகளுக்கு நம்ம சேனலை சப்ஸ்கிரைப் பண்ணுங்க!", "english_caption": "Subscribe for more amazing science facts", "video_keyword": "space technology"}
        ]
    },
    {
        "title": "மரியானா அகழியின் ஆழத்தில் என்ன இருக்கிறது? #Shorts #TamilScience",
        "description": "கடலின் மிக ஆழமான மரியானா அகழியின் ரகசியங்கள்! #Shorts #TamilScience #Reels",
        "scenes": [
            {"tamil_voice": "எவரெஸ்ட் சிகரத்தைத் தூக்கி கடலுக்குள்ள போட்டா கூட முழுசா மூழ்கிடும்னு தெரியுமா?", "english_caption": "Mount Everest could sink inside this ocean trench", "video_keyword": "deep ocean"},
            {"tamil_voice": "பசிபிக் கடல்ல இருக்கிற மரியானா அகழி பதினொரு கிலோமீட்டருக்கும் அதிக ஆழம் கொண்டது!", "english_caption": "Mariana Trench is over 11 kilometers deep", "video_keyword": "underwater sea"},
            {"tamil_voice": "இங்க சூரிய வெளிச்சமே போகாது ஆனா இருட்டுல ஒளிர்கிற விசித்திர மீன்கள் வாழுது.", "english_caption": "Bioluminescent creatures live in total darkness", "video_keyword": "jellyfish ocean"},
            {"tamil_voice": "தினமும் புதுத் தகவல் தெரிஞ்சுக்க நம்மோடு இணைந்திருங்கள்!", "english_caption": "Stay tuned for daily amazing facts", "video_keyword": "coral reef"}
        ]
    },
    {
        "title": "நிலவில் மனிதன் வைத்த காலடி ஏன் அழியவில்லை? #Shorts #TamilSpace",
        "description": "50 ஆண்டுகளுக்கு மேலாகியும் நிலவில் உள்ள காலடித் தடம் ஏன் அழியவில்லை? #Shorts #TamilSpace #Reels",
        "scenes": [
            {"tamil_voice": "அம்பது வருஷத்துக்கு முன்னாடி நிலவுல வச்ச காலடித் தடம் இன்னும் அப்படியே இருக்கு!", "english_caption": "Neil Armstrong's footprint is still on the Moon", "video_keyword": "moon space"},
            {"tamil_voice": "பூமியில காற்றும் மழையும் இருக்கிறதால தடயங்கள் உடனே அழிஞ்சிடும்.", "english_caption": "Wind and rain erase footprints quickly on Earth", "video_keyword": "rain nature"},
            {"tamil_voice": "ஆனா நிலவுல காற்றோ தண்ணீரோ கிடையாது அதனால லட்சம் வருஷம் ஆனாலும் அழியாது!", "english_caption": "With no wind or water it lasts millions of years", "video_keyword": "astronaut space"},
            {"tamil_voice": "விண்வெளி அதிசயங்களுக்கு நம்ம சேனலை ஃபாலோ பண்ணுங்க!", "english_caption": "Follow for daily space wonders", "video_keyword": "stars cosmos"}
        ]
    }
]

def get_topic():
    trends = []
    tr_url = "https://trends." + "google." + "com/trending/rss"
    for geo in ["IN", "US"]:
        try:
            r = requests.get(tr_url, params={"geo": geo}, timeout=12)
            root = ET.fromstring(r.content)
            for item in root.findall(".//item/title")[:8]:
                if item.text:
                    trends.append(item.text.strip())
        except Exception:
            pass
    return random.choice(trends) if trends else "விண்வெளி மற்றும் அறிவியல் அதிசயம்"

def generate_script():
    topic = get_topic()
    prompt = f"""Topic: {topic} (#{random.randint(100,999)}). Write a 35s engaging story in simple spoken Tamil for YouTube Shorts. Return ONLY valid JSON: {{"title":"Title #Shorts","description":"Desc #Shorts #Reels","scenes":[{{"tamil_voice":"...","english_caption":"...","video_keyword":"science"}},{{"tamil_voice":"...","english_caption":"...","video_keyword":"space"}},{{"tamil_voice":"...","english_caption":"...","video_keyword":"nature"}},{{"tamil_voice":"...","english_caption":"...","video_keyword":"technology"}}]}}"""
    ai_url = "https://text." + "pollinations." + "ai/"
    try:
        r = requests.get(ai_url + requests.utils.quote(prompt), timeout=25)
        if r.status_code == 200 and "{" in r.text:
            data = json.loads(r.text[r.text.find("{"):r.text.rfind("}")+1])
            if len(data.get("scenes", [])) >= 3:
                return data
    except Exception:
        pass
    if GEMINI_KEY:
        client = genai.Client(api_key=GEMINI_KEY)
        for m in ["gemini-2.5-flash", "gemini-2.5-flash-lite"]:
            try:
                res = client.models.generate_content(model=m, contents=prompt)
                txt = res.text.strip().replace("```json", "").replace("```", "").strip()
                return json.loads(txt)
            except Exception:
                time.sleep(1)
    return random.choice(STORIES)

async def make_voice(text, filename):
    await edge_tts.Communicate(text, "ta-IN-ValluvarNeural", rate="+3%", pitch="-1Hz").save(filename)

def get_video(keyword, idx, duration):
    px_url = "https://pixabay." + "com/api/videos/"
    for q in [keyword, "nature", "abstract", "ocean"]:
        try:
            r = requests.get(px_url, params={"key": PIXABAY_KEY, "q": q, "per_page": 10}, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            if r.status_code == 200 and r.text.strip().startswith("{"):
                hits = r.json().get("hits", [])
                if hits:
                    random.shuffle(hits)
                    for item in hits:
                        v = item.get("videos", {})
                        link = v.get("medium", {}).get("url") or v.get("small", {}).get("url")
                        if link:
                            path = f"bg_{idx}.mp4"
                            with open(path, "wb") as f:
                                f.write(requests.get(link, timeout=40).content)
                            clip = VideoFileClip(path).without_audio()
                            clip = clip.loop(duration=duration) if clip.duration < duration else clip.subclip(0, duration)
                            w, h = clip.size
                            tw = int(h * 9 / 16)
                            if w > tw:
                                clip = clip.crop(x_center=w / 2, width=tw)
                            return clip.resize((720, 1280))
        except Exception:
            time.sleep(1)
    raise RuntimeError("Pixabay failed")

def make_caption(eng_text, duration, idx):
    img = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(fp, 40) if os.path.exists(fp) else ImageFont.load_default()
    words, lines, cur = eng_text.split(), [], ""
    for w in words:
        if len(cur + " " + w) <= 24:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    y = 960
    for i, line in enumerate(lines[:3]):
        bbox = draw.textbbox((0, 0), line, font=font)
        x = (720 - (bbox[2] - bbox[0])) // 2
        color = (255, 220, 0, 255) if i == 0 else (255, 255, 255, 255)
        draw.text((x + 3, y + 3), line, font=font, fill=(0, 0, 0, 230))
        draw.text((x, y), line, font=font, fill=color)
        y += 52
    cp = f"cap_{idx}.png"
    img.save(cp)
    return ImageClip(cp).set_duration(duration)

async def build_video():
    data = generate_script()
    clips = []
    for i, s in enumerate(data["scenes"]):
        af = f"voice_{i}.mp3"
        await make_voice(s["tamil_voice"], af)
        ac = AudioFileClip(af)
        dur = ac.duration + 0.25
        clips.append(CompositeVideoClip([get_video(s["video_keyword"], i, dur), make_caption(s["english_caption"], dur, i)]).set_audio(ac))
    fv = concatenate_videoclips(clips, method="compose")
    fv.write_videofile("tamil_short.mp4", fps=24, codec="libx264", audio_codec="aac", preset="fast", ffmpeg_params=["-crf", "28"])
    with open("video_info.json", "w", encoding="utf-8") as f:
        json.dump({"title": data["title"], "description": data["description"]}, f, ensure_ascii=False)

if __name__ == "__main__":
    asyncio.run(build_video())
