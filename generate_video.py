import os, json, asyncio, random, time, re, requests
import numpy as np
import xml.etree.ElementTree as ET
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import AudioFileClip, AudioClip, CompositeAudioClip, ImageClip, CompositeVideoClip, concatenate_videoclips

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")

STORIES = [
    {"title": "நடுக்கடலில் மர்மமாக மறைந்த கப்பலின் ரகசியம்! #Shorts #TamilStory", "description": "திகில் உண்மை! #Shorts #TamilStory #Reels", "scenes": [
        {"tamil_voice": "ஆயிரத்து தொள்ளாயிரத்து நாற்பத்தேழாம் ஆண்டு, நடுக்கடல்ல போய்க்கிட்டு இருந்த ஒரு கப்பல்ல இருந்து திடீர்னு ஒரு அவசர சிக்னல் வந்துச்சு.", "english_caption": "In 1947, a ship sent a distress signal", "image_prompt": "mysterious vintage ship in foggy dark ocean cinematic 9:16"},
        {"tamil_voice": "அந்தச் செய்தியில, கப்பல்ல இருந்த எல்லாரும் இறந்துட்டாங்க, நானும் இப்போ சாகப்போறேன்னு ஒரு குரல் மட்டும் கேட்டுச்சு.", "english_caption": "Everyone on board is dead, a voice whispered", "image_prompt": "abandoned ship deck mist eerie lighting cinematic 9:16"},
        {"tamil_voice": "உடனே மீட்புக் குழு அங்க போய் பார்த்தப்போ, கப்பல்ல இருந்த எல்லாருமே கண்கள் திறந்த நிலையில உறைஞ்சு போய் கிடந்தாங்க.", "english_caption": "Rescuers found the crew frozen in fear", "image_prompt": "mysterious compass and map on wooden ship table dark 9:16"},
        {"tamil_voice": "ஆனா அவங்க உடம்புல ஒரு சின்ன காயம் கூட இல்ல, இன்னைக்கு வரைக்கும் அந்த மர்மம் யாராலயும் கண்டுபிடிக்க முடியல!", "english_caption": "Not a single scratch, still an unsolved mystery", "image_prompt": "deep dark ocean waves under moonlight mysterious 9:16"}
    ]},
    {"title": "பூமியில் மனிதர்கள் திடீரென மறைந்தால் என்ன நடக்கும்? #Shorts #TamilScience", "description": "அறிவியல் உண்மை! #Shorts #TamilScience #Reels", "scenes": [
        {"tamil_voice": "இந்த நொடியில பூமியில இருக்கிற எல்லா மனிதர்களும் திடீர்னு மறைஞ்சு போனா என்ன நடக்கும்னு யோசிச்சிருக்கீங்களா?", "english_caption": "What if every human vanished right now?", "image_prompt": "empty modern city street at twilight cinematic 9:16"},
        {"tamil_voice": "வெறும் இருபத்தி நாலு மணி நேரத்துல உலகம் முழுக்க இருக்கிற மின்சாரம் நின்னு போய், பூமியே இருட்டுல மூழ்கிடும்.", "english_caption": "Within 24 hours, all power grids fail", "image_prompt": "dark city skyline at night starry sky above 9:16"},
        {"tamil_voice": "ஒரு வருஷத்துல நம்ம பெரிய கட்டிடங்கள், ரோடுகள் எல்லாத்தையும் காடுகளும் செடிகளும் முழுசா ஆக்கிரமிச்சுடும்.", "english_caption": "In one year, nature reclaims the cities", "image_prompt": "overgrown green vines covering skyscrapers nature 9:16"},
        {"tamil_voice": "நூறு வருஷத்துல மனிதர்கள் இங்க வாழ்ந்த தடயமே இல்லாம பூமி மறுபடியும் புதுசா மாறிடும்!", "english_caption": "In 100 years, Earth heals without a trace", "image_prompt": "lush green waterfall paradise untouched nature 9:16"}
    ]}
]

def is_clean_tamil(t):
    return len(re.findall(r'[\u0B80-\u0BFF]', t)) >= 15 and len(re.findall(r'[\u0900-\u097F\u0C00-\u0D7F]', t)) == 0

def generate_script():
    tr = []
    for g in ["IN", "US"]:
        try:
            r = requests.get("https://trends." + "google." + "com/trending/rss", params={"geo": g}, timeout=10)
            tr += [i.text.strip() for i in ET.fromstring(r.content).findall(".//item/title")[:6] if i.text]
        except Exception:
            pass
    topic = random.choice(tr) if tr else "விண்வெளி மற்றும் மனித மூளை ரகசியங்கள்"
    prompt = f'Topic: {topic} (#{random.randint(100,999)}). Write a 35s storytelling script for YouTube Shorts. RULE: tamil_voice MUST be 100% pure Tamil script ONLY (தமிழ் எழுத்துக்கள் மட்டுமே), soft storytelling spoken Tamil. Return ONLY JSON: {{"title":"தமிழ் தலைப்பு #Shorts","description":"தமிழ் விளக்கம் #Shorts #Reels","scenes":[{{"tamil_voice":"...","english_caption":"...","image_prompt":"cinematic 9:16 scene"}}]}} (4 scenes).'
    for fn in [
        lambda: requests.get("https://text." + "pollinations." + "ai/" + requests.utils.quote(prompt), timeout=25).text,
        lambda: genai.Client(api_key=GEMINI_KEY).models.generate_content(model="gemini-2.5-flash", contents=prompt).text if GEMINI_KEY else ""
    ]:
        try:
            raw = fn()
            if "{" in raw:
                d = json.loads(raw[raw.find("{"):raw.rfind("}")+1])
                if len(d.get("scenes", [])) >= 3 and all(is_clean_tamil(s.get("tamil_voice", "")) for s in d["scenes"]):
                    return d
        except Exception:
            pass
    return random.choice(STORIES)

def make_bgm(dur):
    ch = [220.0, 261.63, 329.63, 196.0]
    def f_snd(t):
        idx = ((t / 3.0).astype(int) if isinstance(t, np.ndarray) else int(t / 3.0)) % 4
        freq = np.array([ch[i] for i in idx]) if isinstance(t, np.ndarray) else ch[idx]
        w = 0.045 * (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(3 * np.pi * freq * t))
        return np.column_stack((w, w)) if isinstance(t, np.ndarray) else [w, w]
    return AudioClip(f_snd, duration=dur, fps=44100)

def get_bg(prompt, idx, dur):
    p = f"sc_{idx}.jpg"
    try:
        r = requests.get(f"https://pollinations.ai{requests.utils.quote(prompt)}?width=720&height=1280&nologo=true&seed={random.randint(1,99999)}", timeout=35)
        if r.status_code == 200 and len(r.content) > 5000:
            open(p, "wb").write(r.content)
    except Exception:
        pass
    if not os.path.exists(p):
        Image.new("RGB", (720, 1280), (18, 28, 52)).save(p)
    return ImageClip(p).resize((720, 1280)).set_duration(dur).resize(lambda t: 1.0 + 0.05 * (t / max(dur, 1)))

def make_cap(txt, dur, idx):
    img = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(fp, 38) if os.path.exists(fp) else ImageFont.load_default()
    words, lines, cur = txt.split(), [], ""
    for w in words:
        cur, lines = ((cur + " " + w).strip(), lines) if len(cur + " " + w) <= 25 else (w, lines + [cur])
    lines = (lines + [cur])[:3]
    for i, line in enumerate(lines):
        bb = draw.textbbox((0, 0), line, font=font)
        x, y = (720 - (bb[2] - bb[0])) // 2, 970 + i * 50
        draw.text((x + 3, y + 3), line, font=font, fill=(0, 0, 0, 230))
        draw.text((x, y), line, font=font, fill=(255, 220, 0, 255) if i == 0 else (255, 255, 255, 255))
    cp = f"cp_{idx}.png"
    img.save(cp)
    return ImageClip(cp).set_duration(dur)

async def build_video():
    data = generate_script()
    clips = []
    for i, s in enumerate(data["scenes"]):
        af = f"v_{i}.mp3"
        await edge_tts.Communicate(s["tamil_voice"], "ta-IN-PallaviNeural", rate="-2%", pitch="-2Hz").save(af)
        ac = AudioFileClip(af)
        dur = ac.duration + 0.3
        clips.append(CompositeVideoClip([get_bg(s.get("image_prompt", "space"), i, dur), make_cap(s["english_caption"], dur, i)], size=(720, 1280)).set_audio(ac))
    fv = concatenate_videoclips(clips, method="compose")
    fv = fv.set_audio(CompositeAudioClip([fv.audio, make_bgm(fv.duration)]))
    fv.write_videofile("tamil_short.mp4", fps=24, codec="libx264", audio_codec="aac", preset="fast", ffmpeg_params=["-crf", "28"])
    json.dump({"title": data["title"], "description": data["description"]}, open("video_info.json", "w", encoding="utf-8"), ensure_ascii=False)

if __name__ == "__main__":
    asyncio.run(build_video())
