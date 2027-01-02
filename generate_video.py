import os, json, asyncio, random, time, re, requests
import numpy as np
from urllib.parse import urlunparse
from google import genai
import edge_tts
from PIL import Image
from moviepy.editor import VideoFileClip, AudioFileClip, AudioClip, CompositeAudioClip, ImageClip, concatenate_videoclips

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")

STORIES = [
    {"title": "நடுக்கடலில் மர்மமாக மறைந்த கப்பலின் ரகசியம்! #Shorts #TamilStory", "description": "திகில் உண்மை! #Shorts #TamilStory #Reels", "scenes": [
        {"tamil_voice": "ஆயிரத்து தொள்ளாயிரத்து நாற்பத்தேழாம் ஆண்டு, நடுக்கடல்ல போய்க்கிட்டு இருந்த ஒரு கப்பல்ல இருந்து திடீர்னு ஒரு அவசர சிக்னல் வந்துச்சு.", "topic": "ship ocean"},
        {"tamil_voice": "அந்தச் செய்தியில, கப்பல்ல இருந்த எல்லாரும் இறந்துட்டாங்க, நானும் இப்போ சாகப்போறேன்னு ஒரு குரல் மட்டும் கேட்டுச்சு.", "topic": "foggy sea"},
        {"tamil_voice": "உடனே மீட்புக் குழு அங்க போய் பார்த்தப்போ, கப்பல்ல இருந்த எல்லாருமே கண்கள் திறந்த நிலையில உறைஞ்சு போய் கிடந்தாங்க.", "topic": "compass map"},
        {"tamil_voice": "ஆனா அவங்க உடம்புல ஒரு சின்ன காயம் கூட இல்ல, இன்னைக்கு வரைக்கும் அந்த மர்மம் யாராலயும் கண்டுபிடிக்க முடியல!", "topic": "moonlight ocean"}
    ]},
    {"title": "பூமியில் மனிதர்கள் திடீரென மறைந்தால் என்ன நடக்கும்? #Shorts #TamilScience", "description": "அறிவியல் உண்மை! #Shorts #TamilScience #Reels", "scenes": [
        {"tamil_voice": "இந்த நொடியில பூமியில இருக்கிற எல்லா மனிதர்களும் திடீர்னு மறைஞ்சு போனா என்ன நடக்கும்னு யோசிச்சிருக்கீங்களா?", "topic": "city street"},
        {"tamil_voice": "வெறும் இருபத்தி நாலு மணி நேரத்துல உலகம் முழுக்க இருக்கிற மின்சாரம் நின்னு போய், பூமியே இருட்டுல மூழ்கிடும்.", "topic": "night sky"},
        {"tamil_voice": "ஒரு வருஷத்துல நம்ம பெரிய கட்டிடங்கள், ரோடுகள் எல்லாத்தையும் காடுகளும் செடிகளும் முழுசா ஆக்கிரமிச்சுடும்.", "topic": "forest trees"},
        {"tamil_voice": "நூறு வருஷத்துல மனிதர்கள் இங்க வாழ்ந்த தடயமே இல்லாம பூமி மறுபடியும் புதுசா மாறிடும்!", "topic": "waterfall nature"}
    ]}
]

def generate_script():
    if GEMINI_KEY:
        prompt = f'Write a 35s emotional storytelling script in 100% pure Tamil script ONLY (தமிழ் எழுத்துக்கள் மட்டுமே, NO English words). Seed: {random.randint(1,9999)}. Return ONLY JSON: {{"title":"தமிழ் தலைப்பு #Shorts","description":"தமிழ் விளக்கம் #Shorts #Reels","scenes":[{{"tamil_voice":"தூய தமிழ் வாக்கியம்","topic":"1 word english noun like ocean, forest, space, city"}}]}} (4 scenes).'
        try:
            res = genai.Client(api_key=GEMINI_KEY).models.generate_content(model="gemini-2.5-flash", contents=prompt).text
            d = json.loads(res[res.find("{"):res.rfind("}")+1])
            if len(d.get("scenes", [])) >= 3 and all(len(re.findall(r'[\u0B80-\u0BFF]', s["tamil_voice"])) > 20 for s in d["scenes"]):
                return d
        except Exception:
            pass
    return random.choice(STORIES)

def make_bgm(dur):
    ch = [220.0, 261.63, 329.63, 196.0]
    def f_snd(t):
        idx = ((t / 3.0).astype(int) if isinstance(t, np.ndarray) else int(t / 3.0)) % 4
        freq = np.array([ch[i] for i in idx]) if isinstance(t, np.ndarray) else ch[idx]
        w = 0.04 * (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(3 * np.pi * freq * t))
        return np.column_stack((w, w)) if isinstance(t, np.ndarray) else [w, w]
    return AudioClip(f_snd, duration=dur, fps=44100)

def get_visual(topic, idx, dur):
    hdr = {"User-Agent": "TamilShortsBot/1.0"}
    px_api = urlunparse(("https", "pixabay." + "com", "/api/videos/", "", "", ""))
    wm_api = urlunparse(("https", "commons." + "wikimedia." + "org", "/w/api.php", "", "", ""))
    for q in [topic, "nature", "ocean", "space", "sky"]:
        try:
            r = requests.get(px_api, params={"key": PIXABAY_KEY, "q": q, "per_page": 8}, headers=hdr, timeout=12)
            if r.status_code == 200 and r.text.strip().startswith("{"):
                hits = r.json().get("hits", [])
                if hits:
                    v = random.choice(hits).get("videos", {})
                    link = v.get("medium", {}).get("url") or v.get("small", {}).get("url")
                    if link:
                        vp = f"vbg_{idx}.mp4"
                        open(vp, "wb").write(requests.get(link, timeout=25).content)
                        c = VideoFileClip(vp).without_audio()
                        c = c.loop(duration=dur) if c.duration < dur else c.subclip(0, dur)
                        w, h = c.size
                        tw = int(h * 9 / 16)
                        if w > tw:
                            c = c.crop(x_center=w // 2, width=tw)
                        return c.resize((720, 1280))
        except Exception:
            pass
        try:
            r = requests.get(wm_api, params={"action": "query", "generator": "search", "gsrsearch": f"filetype:bitmap {q}", "gsrnamespace": 6, "gsrlimit": 6, "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 800, "format": "json"}, headers=hdr, timeout=12).json()
            pages = list(r.get("query", {}).get("pages", {}).values())
            random.shuffle(pages)
            for pg in pages:
                u = pg.get("imageinfo", [{}])[0].get("thumburl")
                if u:
                    ip = f"ibg_{idx}.jpg"
                    data = requests.get(u, headers=hdr, timeout=15).content
                    if len(data) > 8000:
                        open(ip, "wb").write(data)
                        im = Image.open(ip).convert("RGB")
                        w, h = im.size
                        tw = int(h * 9 / 16)
                        if w > tw:
                            im = im.crop(((w - tw) // 2, 0, (w + tw) // 2, h))
                        im.resize((720, 1280)).save(ip)
                        return ImageClip(ip).set_duration(dur).resize(lambda t: 1.0 + 0.05 * (t / max(dur, 1)))
        except Exception:
            time.sleep(1)
    raise RuntimeError("Visual fetch failed")

async def build_video():
    data = generate_script()
    clips = []
    for i, s in enumerate(data["scenes"]):
        af = f"v_{i}.mp3"
        try:
            await edge_tts.Communicate(s["tamil_voice"], "ta-LK-SaranyaNeural", rate="-3%", pitch="-1Hz").save(af)
        except Exception:
            await edge_tts.Communicate(s["tamil_voice"], "ta-IN-PallaviNeural", rate="-3%", pitch="-1Hz").save(af)
        ac = AudioFileClip(af)
        dur = ac.duration + 0.3
        clips.append(get_visual(s.get("topic", "nature"), i, dur).set_audio(ac))
    fv = concatenate_videoclips(clips, method="compose")
    fv = fv.set_audio(CompositeAudioClip([fv.audio, make_bgm(fv.duration)]))
    fv.write_videofile("tamil_short.mp4", fps=24, codec="libx264", audio_codec="aac", preset="fast", ffmpeg_params=["-crf", "28"])
    json.dump({"title": data["title"], "description": data["description"]}, open("video_info.json", "w", encoding="utf-8"), ensure_ascii=False)

if __name__ == "__main__":
    asyncio.run(build_video())
