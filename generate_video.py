import os, json, asyncio, random, time, re, requests
import numpy as np
from urllib.parse import urlunparse
from google import genai
import edge_tts
from PIL import Image, ImageDraw
from moviepy.editor import AudioFileClip, AudioClip, CompositeAudioClip, ImageClip, concatenate_videoclips

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")

STORIES = [
    {"title": "நடுக்கடலில் மர்மமாக மறைந்த கப்பலின் ரகசியம்! #Shorts #TamilStory", "description": "திகில் உண்மை! #Shorts #TamilStory #Reels", "scenes": [
        "ஆயிரத்து தொள்ளாயிரத்து நாற்பத்தேழாம் ஆண்டு, நடுக்கடல்ல போய்க்கிட்டு இருந்த ஒரு கப்பல்ல இருந்து திடீர்னு ஒரு அவசர சிக்னல் வந்துச்சு.",
        "அந்தச் செய்தியில, கப்பல்ல இருந்த எல்லாரும் இறந்துட்டாங்க, நானும் இப்போ சாகப்போறேன்னு ஒரு குரல் மட்டும் கேட்டுச்சு.",
        "உடனே மீட்புக் குழு அங்க போய் பார்த்தப்போ, கப்பல்ல இருந்த எல்லாருமே கண்கள் திறந்த நிலையில உறைஞ்சு போய் கிடந்தாங்க.",
        "ஆனா அவங்க உடம்புல ஒரு சின்ன காயம் கூட இல்ல, இன்னைக்கு வரைக்கும் அந்த மர்மம் யாராலயும் கண்டுபிடிக்க முடியல!"
    ]},
    {"title": "பூமியில் மனிதர்கள் திடீரென மறைந்தால் என்ன நடக்கும்? #Shorts #TamilScience", "description": "அறிவியல் உண்மை! #Shorts #TamilScience #Reels", "scenes": [
        "இந்த நொடியில பூமியில இருக்கிற எல்லா மனிதர்களும் திடீர்னு மறைஞ்சு போனா என்ன நடக்கும்னு யோசிச்சிருக்கீங்களா?",
        "வெறும் இருபத்தி நாலு மணி நேரத்துல உலகம் முழுக்க இருக்கிற மின்சாரம் நின்னு போய், பூமியே இருட்டுல மூழ்கிடும்.",
        "ஒரு வருஷத்துல நம்ம பெரிய கட்டிடங்கள், ரோடுகள் எல்லாத்தையும் காடுகளும் செடிகளும் முழுசா ஆக்கிரமிச்சுடும்.",
        "நூறு வருஷத்துல மனிதர்கள் இங்க வாழ்ந்த தடயமே இல்லாம பூமி மறுபடியும் புதுசா மாறிடும்!"
    ]}
]

def generate_script():
    if GEMINI_KEY:
        prompt = f'Write a 35s emotional storytelling script in 100% pure Tamil script ONLY (தமிழ் எழுத்துக்கள் மட்டுமே, NO English words). Seed: {random.randint(1,9999)}. Return ONLY JSON: {{"title":"தமிழ் தலைப்பு #Shorts","description":"தமிழ் விளக்கம் #Shorts #Reels","keyword":"1 word english nature topic like ocean, forest, mountain, sky","scenes":["தூய தமிழ் வரி 1","தூய தமிழ் வரி 2","தூய தமிழ் வரி 3","தூய தமிழ் வரி 4"]}}.'
        try:
            res = genai.Client(api_key=GEMINI_KEY).models.generate_content(model="gemini-2.5-flash", contents=prompt).text
            d = json.loads(res[res.find("{"):res.rfind("}")+1])
            if len(d.get("scenes", [])) >= 3 and all(len(re.findall(r'[\u0B80-\u0BFF]', s)) > 15 for s in d["scenes"]):
                return d
        except Exception:
            pass
    st = random.choice(STORIES)
    st["keyword"] = "ocean nature"
    return st

def fetch_4_photos(keyword):
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    wm_api = urlunparse(("https", "commons." + "wikimedia." + "org", "/w/api.php", "", "", ""))
    saved = []
    for q in [keyword, "landscape nature", "ocean sunset"]:
        if len(saved) >= 4:
            break
        try:
            r = requests.get(wm_api, params={"action": "query", "generator": "search", "gsrsearch": f"filetype:bitmap {q}", "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 800, "format": "json"}, headers=hdr, timeout=15).json()
            pages = list(r.get("query", {}).get("pages", {}).values())
            random.shuffle(pages)
            for pg in pages:
                u = pg.get("imageinfo", [{}])[0].get("thumburl")
                if u:
                    data = requests.get(u, headers=hdr, timeout=15).content
                    if len(data) > 10000:
                        fn = f"photo_{len(saved)}.jpg"
                        open(fn, "wb").write(data)
                        im = Image.open(fn).convert("RGB")
                        w, h = im.size
                        tw = int(h * 9 / 16)
                        if w > tw:
                            im = im.crop(((w - tw) // 2, 0, (w + tw) // 2, h))
                        im.resize((720, 1280)).save(fn)
                        saved.append(fn)
                        time.sleep(0.5)
                        if len(saved) >= 4:
                            break
        except Exception:
            pass
    while len(saved) < 4:
        fn = f"photo_{len(saved)}.jpg"
        if saved:
            Image.open(saved[0]).save(fn)
        else:
            im = Image.new("RGB", (720, 1280), (20, 40, 80))
            ImageDraw.Draw(im).ellipse([160, 440, 560, 840], fill=(255, 190, 60))
            im.save(fn)
        saved.append(fn)
    return saved

def make_bgm(dur):
    ch = [220.0, 261.63, 329.63, 196.0]
    def f_snd(t):
        idx = ((t / 3.0).astype(int) if isinstance(t, np.ndarray) else int(t / 3.0)) % 4
        freq = np.array([ch[i] for i in idx]) if isinstance(t, np.ndarray) else ch[idx]
        w = 0.04 * (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(3 * np.pi * freq * t))
        return np.column_stack((w, w)) if isinstance(t, np.ndarray) else [w, w]
    return AudioClip(f_snd, duration=dur, fps=44100)

async def build_video():
    data = generate_script()
    photos = fetch_4_photos(data.get("keyword", "nature"))
    clips = []
    for i, line in enumerate(data["scenes"][:4]):
        af = f"v_{i}.mp3"
        try:
            await edge_tts.Communicate(line, "ta-LK-SaranyaNeural", rate="-3%", pitch="-1Hz").save(af)
        except Exception:
            await edge_tts.Communicate(line, "ta-IN-PallaviNeural", rate="-3%", pitch="-1Hz").save(af)
        ac = AudioFileClip(af)
        dur = ac.duration + 0.3
        c = ImageClip(photos[i]).set_duration(dur).resize(lambda t: 1.0 + 0.05 * (t / max(dur, 1)))
        clips.append(c.set_audio(ac))
    fv = concatenate_videoclips(clips, method="compose")
    fv = fv.set_audio(CompositeAudioClip([fv.audio, make_bgm(fv.duration)]))
    fv.write_videofile("tamil_short.mp4", fps=24, codec="libx264", audio_codec="aac", preset="fast", ffmpeg_params=["-crf", "28"])
    json.dump({"title": data["title"], "description": data["description"]}, open("video_info.json", "w", encoding="utf-8"), ensure_ascii=False)

if __name__ == "__main__":
    asyncio.run(build_video())
