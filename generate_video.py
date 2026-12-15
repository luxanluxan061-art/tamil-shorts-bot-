import os, json, asyncio, random, time, requests
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")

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
    1. 'tamil_voice': இது இயல்பான, நண்பரிடம் பேசுவது போன்ற 'பேச்சுத் தமிழில்' (Spoken Tamil - உதாரணம்: நம்ம தெருவுல, ஏன் தெரியுமா, ஆனா இங்கதான் ஒரு ஆபத்து இருக்கு) இருக்க வேண்டும். புத்தகத் தமிழ் வேண்டாம்!
    2. 'english_caption': அந்தத் தமிழ் வரியின் சுருக்கமான ஆங்கில மொழிபெயர்ப்பு (திரையில் காட்டுவதற்காக).
    3. 'video_keyword': அந்தக் காட்சிக்குப் பொருத்தமான 2 ஆங்கில வார்த்தைகள் (Pixabay வீடியோ தேட).
    4. பதிலை கீழ்க்கண்ட JSON வடிவத்தில் மட்டுமே தா:
    {{
      "title": "சுவாரசியமான தமிழ் தலைப்பு #Shorts #TamilScience",
      "scenes": [
        {{"tamil_voice": "முதல் காட்சி பேச்சுத் தமிழ் வரிகள்", "english_caption": "Short English caption", "video_keyword": "electricity wires"}},
        {{"tamil_voice": "இரண்டாம் காட்சி பேச்சுத் தமிழ் வரிகள்", "english_caption": "Short English caption", "video_keyword": "science physics"}},
        {{"tamil_voice": "மூன்றாம் காட்சி பேச்சுத் தமிழ் வரிகள்", "english_caption": "Short English caption", "video_keyword": "lightning energy"}},
        {{"tamil_voice": "நான்காம் காட்சி பேச்சுத் தமிழ் வரிகள்", "english_caption": "Short English caption", "video_keyword": "earth space"}}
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
        "scenes": [
            {"tamil_voice": "நம்ம தெருவுல இருக்கிற கரண்ட் கம்பியில ஆயிரக்கணக்கான வோல்ட் மின்சாரம் ஓடிக்கிட்டு இருக்கு. நாம தொட்டா ஒரே செகண்ட்ல சாம்பலாகிடுவோம்.", "english_caption": "Thousands of volts flow through our street power lines", "video_keyword": "power lines"},
            {"tamil_voice": "ஆனா அதே கம்பியில சாதாரணமா உட்கார்ந்திருக்கிற காக்காவுக்கு மட்டும் ஏன் ஷாக் அடிக்கவே மாட்டேங்குது?", "english_caption": "Why does a crow sitting there never get shocked?", "video_keyword": "bird wire"},
            {"tamil_voice": "கரண்ட் எப்பவுமே அதிக அழுத்தம் இருக்கிற இடத்துல இருந்து குறைந்த அழுத்தம் நோக்கித்தான் பாயும். ஒரே கம்பியில ரெண்டு காலையும் வைக்கும்போது வோல்டேஜ் வித்தியாசம் இருக்காது.", "english_caption": "With zero voltage difference current skips the body", "video_keyword": "electricity sparks"},
            {"tamil_voice": "ஆனா தப்பித்தவறி பக்கத்து கம்பியில இறக்கை பட்டா சர்க்யூட் கம்ப்ளீட் ஆகி பயங்கரமா ஷாக் அடிச்சிடும்!", "english_caption": "If the wing touches another wire circuit completes", "video_keyword": "lightning storm"}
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
    final_video.write_videofile("tamil_short.mp4", fps=24, codec="libx264", audio_codec="aac")
    with open("video_info.json", "w", encoding="utf-8") as f:
        json.dump({"title": data["title"]}, f, ensure_ascii=False)

if __name__ == "__main__":
    asyncio.run(build_video())
