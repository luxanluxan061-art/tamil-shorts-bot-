import os, json, asyncio, random, time, requests
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

TOPICS = [
    "உளவியல் மற்றும் மனித மனம் பற்றிய ஆச்சரியமான உண்மைகள் (Psychology Facts)",
    "வரலாற்றில் மறைக்கப்பட்ட மர்மங்கள் மற்றும் அறிவியல் அதிசயங்கள் (History & Mystery)",
    "AI தொழில்நுட்பம் மற்றும் எதிர்காலப் பணம் சம்பாதிக்கும் வழிகள் (AI & Money Tips)"
]

BACKUP_SCRIPTS = [
    {
        "title": "மனித மூளையின் ஆச்சரியமான 3 ரகசியங்கள்! #Shorts #TamilFacts",
        "scenes": [
            {"tamil_text": "நம் மூளை ஒரு நாளைக்கு அறுபதாயிரம் எண்ணங்களை உருவாக்குகிறது என்பது உங்களுக்குத் தெரியுமா?", "image_prompt": "cinematic vertical 9:16 glowing human brain neural network universe"},
            {"tamil_text": "அதில் சுமார் எண்பது சதவீத எண்ணங்கள் எதிர்மறையானவை என்று உளவியல் ஆய்வுகள் கூறுகின்றன.", "image_prompt": "cinematic vertical 9:16 mysterious dark silhouette thinking deep psychology"},
            {"tamil_text": "ஆனால் தினமும் ஐந்து நிமிடம் நன்றி உணர்வுடன் சிந்தித்தால் மூளையின் மகிழ்ச்சி ஹார்மோன் அதிகரிக்கும்.", "image_prompt": "cinematic vertical 9:16 golden sunrise peaceful mind meditation"},
            {"tamil_text": "இது போன்ற சுவாரசியமான தகவல்களுக்கு இப்போதே சப்ஸ்கிரைப் செய்யுங்கள்!", "image_prompt": "cinematic vertical 9:16 futuristic glowing golden light inspiration"}
        ]
    },
    {
        "title": "AI மூலம் தூங்கும்போதும் பணம் சம்பாதிப்பது எப்படி? #Shorts #TamilTech",
        "scenes": [
            {"tamil_text": "எதிர்காலத்தில் மனிதர்களை விட AI ஏஜென்ட்களே இணையத்தில் அதிகம் பணியாற்றப் போகின்றன.", "image_prompt": "cinematic vertical 9:16 futuristic glowing AI robot working on holograms"},
            {"tamil_text": "x402 போன்ற புதிய தொழில்நுட்பங்கள் மூலம் AI பாட்கள் தாங்களாகவே கிரிப்டோ கட்டணம் செலுத்துகின்றன.", "image_prompt": "cinematic vertical 9:16 glowing digital crypto network coins futuristic"},
            {"tamil_text": "நாம் ஒரு பயனுள்ள தகவல் சேவையை உருவாக்கிவிட்டால் 24 மணி நேரமும் வருமானம் ஈட்டலாம்.", "image_prompt": "cinematic vertical 9:16 automated digital income dashboard glowing"},
            {"tamil_text": "புதிய தொழில்நுட்பங்களைக் கற்றுக்கொள்ள நம்மோடு இணைந்திருங்கள்!", "image_prompt": "cinematic vertical 9:16 modern tech studio neon blue gold"}
        ]
    }
]

def generate_script():
    chosen_topic = random.choice(TOPICS)
    prompt = f"""
    தலைப்பு: {chosen_topic}
    YouTube Shorts-க்காக 35 முதல் 40 வினாடிகள் பேசக்கூடிய மிக சுவாரசியமான தமிழ் ஸ்கிரிப்ட் எழுது.
    முதல் வரி பார்ப்பவர்களை உடனே ஈர்க்கும் வகையில் (Hook) இருக்க வேண்டும்.
    பதிலை கீழ்க்கண்ட JSON வடிவத்தில் மட்டுமே தா (வேறு எந்த வார்த்தையும் வேண்டாம்):
    {{
      "title": "ஈர்க்கக்கூடிய தமிழ் தலைப்பு #Shorts #TamilFacts",
      "scenes": [
        {{"tamil_text": "முதல் காட்சிக்கான 2 தமிழ் வரிகள்", "image_prompt": "cinematic vertical 9:16 realistic dramatic illustration of..."}},
        {{"tamil_text": "இரண்டாம் காட்சிக்கான 2 தமிழ் வரிகள்", "image_prompt": "cinematic vertical 9:16 realistic dramatic illustration of..."}},
        {{"tamil_text": "மூன்றாம் காட்சிக்கான 2 தமிழ் வரிகள்", "image_prompt": "cinematic vertical 9:16 realistic dramatic illustration of..."}},
        {{"tamil_text": "நான்காம் காட்சிக்கான 2 தமிழ் வரிகள்", "image_prompt": "cinematic vertical 9:16 realistic dramatic illustration of..."}}
      ]
    }}
    """
    models_to_try = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
    for model_name in models_to_try:
        for _ in range(2):
            try:
                res = client.models.generate_content(model=model_name, contents=prompt)
                text = res.text.strip().replace("```json", "").replace("```", "").strip()
                return json.loads(text)
            except Exception:
                time.sleep(4)
    return random.choice(BACKUP_SCRIPTS)

async def make_voice(text, filename):
    communicate = edge_tts.Communicate(text, "ta-IN-PallaviNeural", rate="+5%")
    await communicate.save(filename)

def create_fallback_image(path, idx):
    colors = [(15, 23, 42), (30, 27, 75), (49, 16, 47), (17, 45, 50)]
    bg = colors[idx % len(colors)]
    img = Image.new("RGB", (720, 1280), color=bg)
    img.save(path)

def download_and_caption(prompt, tamil_text, idx):
    host = "image.pollinations.ai"
    img_url = f"https://{host}/prompt/{requests.utils.quote(prompt)}?width=720&height=1280&nologo=true&seed={random.randint(1,9999)}"
    img_path = f"scene_{idx}.jpg"
    
    success = False
    for _ in range(3):
        try:
            r = requests.get(img_url, timeout=35)
            if r.status_code == 200 and "image" in r.headers.get("Content-Type", ""):
                with open(img_path, "wb") as f:
                    f.write(r.content)
                Image.open(img_path).verify()
                success = True
                break
        except Exception:
            time.sleep(3)
            
    if not success:
        create_fallback_image(img_path, idx)

    img = Image.open(img_path).convert("RGB").resize((720, 1280))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle([(30, 880), (690, 1140)], fill=(0, 0, 0, 185))

    font_path = "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf"
    font = ImageFont.truetype(font_path, 34) if os.path.exists(font_path) else ImageFont.load_default()

    words = tamil_text.split()
    lines, current = [], ""
    for w in words:
        if len(current + " " + w) <= 26:
            current = (current + " " + w).strip()
        else:
            lines.append(current)
            current = w
    if current:
        lines.append(current)

    y = 910
    for line in lines[:4]:
        draw.text((60, y), line, font=font, fill=(255, 230, 0, 255))
        y += 52

    final_img = f"captioned_{idx}.png"
    img.save(final_img)
    return final_img

async def build_video():
    data = generate_script()
    clips = []
    for i, scene in enumerate(data["scenes"]):
        audio_file = f"voice_{i}.mp3"
        await make_voice(scene["tamil_text"], audio_file)
        img_file = download_and_caption(scene["image_prompt"], scene["tamil_text"], i)
        audio_clip = AudioFileClip(audio_file)
        video_clip = ImageClip(img_file).set_duration(audio_clip.duration + 0.3).set_audio(audio_clip)
        clips.append(video_clip)

    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile("tamil_short.mp4", fps=24, codec="libx264", audio_codec="aac")
    with open("video_info.json", "w", encoding="utf-8") as f:
        json.dump({"title": data["title"]}, f, ensure_ascii=False)

if __name__ == "__main__":
    asyncio.run(build_video())
