import os
import json
import random
import requests
from google import genai
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips, concatenate_audioclips

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

# 1. Gemini மூலம் 6 காட்சிகள் கொண்ட விலங்குகளின் குட்டி காமெடி கதை (Visual Story) உருவாக்குதல்
def generate_animal_story():
    prompt = """
    Create a 6-scene visual comedy mini-story featuring cute and funny animals (like cats, dogs, monkeys, birds, pandas, or squirrels) for a 35-to-45-second silent YouTube Short (like Tom & Jerry style).
    There is NO spoken dialogue. The story must flow logically from beginning, funny conflict, to a hilarious ending.
    For each of the 6 scenes, give ONE simple 2-word English search query to find real cute/funny animal videos on Pixabay (avoid green screen).
    
    Reply strictly in valid JSON format:
    {
      "story_title": "Short title",
      "scenes": [
        {"step": 1, "query": "cute cat sleeping", "duration": 6},
        {"step": 2, "query": "funny bird flying", "duration": 6},
        {"step": 3, "query": "cat jumping funny", "duration": 7},
        {"step": 4, "query": "funny dog laughing", "duration": 6},
        {"step": 5, "query": "cat running fast", "duration": 7},
        {"step": 6, "query": "sleepy puppy cute", "duration": 6}
      ]
    }
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    raw_text = response.text.strip()
    if raw_text.startswith("```json"):
        raw_text = raw_text.replace("```json", "").replace("```", "").strip()
    elif raw_text.startswith("```"):
        raw_text = raw_text.replace("```", "").strip()
        
    return json.loads(raw_text)

# 2. Pixabay-யிலிருந்து தரமான விலங்கு வீடியோக்களைப் பதிவிறக்குதல் (Green screen தவிர்த்து)
def download_animal_clips(scenes):
    url = "https://pixabay.com" + "/api/videos/"
    downloaded = []
    used_ids = set()
    
    for idx, scene in enumerate(scenes):
        query = scene["query"]
        duration = scene.get("duration", 6)
        params = {
            "key": PIXABAY_API_KEY,
            "q": query,
            "video_type": "film",
            "safesearch": "true",
            "per_page": 10
        }
        res = requests.get(url, params=params).json()
        hits = res.get("hits", [])
        
        if not hits:
            params["q"] = "cute funny animal"
            res = requests.get(url, params=params).json()
            hits = res.get("hits", [])
            
        chosen_hit = None
        for hit in hits:
            tags = hit.get("tags", "").lower()
            if hit["id"] not in used_ids and "green screen" not in tags and "chroma" not in tags:
                chosen_hit = hit
                used_ids.add(hit["id"])
                break
                
        if not chosen_hit and hits:
            chosen_hit = random.choice(hits)
            
        if chosen_hit:
            # High quality HD வீடியோவைத் தேர்ந்தெடுத்தல்
            videos = chosen_hit["videos"]
            video_url = videos.get("large", videos.get("medium"))["url"]
            video_data = requests.get(video_url).content
            filename = f"animal_{idx}.mp4"
            with open(filename, "wb") as f:
                f.write(video_data)
            downloaded.append((filename, duration))
            
    return downloaded

# 3. தரமான பின்னணி இசையை (BGM) பெறுதல்
def get_background_music(bgm_path="bgm.mp3"):
    if os.path.exists(bgm_path):
        return bgm_path
    # GitHub-இல் bgm.mp3 இல்லையென்றால் இணையத்திலிருந்து இலவச காமெடி இசை பதிவிறக்குதல்
    fallback_urls = [
        "https://pixabay.com",
        "https://pixabay.com"
    ]
    for music_url in fallback_urls:
        try:
            r = requests.get(music_url, timeout=15)
            if r.status_code == 200 and len(r.content) > 10000:
                with open(bgm_path, "wb") as f:
                    f.write(r.content)
                return bgm_path
        except Exception:
            continue
    return None

# 4. முழுத்திரை (Full Screen 1080x1920) மற்றும் தரமான இசையுடன் Shorts உருவாக்குதல்
def build_animal_short(clip_list, output_path="final_short.mp4"):
    processed_clips = []
    target_w, target_h = 1080, 1920
    
    for filename, target_dur in clip_list:
        clip = VideoFileClip(filename).without_audio()
        if clip.duration < target_dur:
            loops = int(target_dur // clip.duration) + 1
            clip = concatenate_videoclips([clip] * loops)
        clip = clip.subclip(0, target_dur)
        
        # முழுத்திரைக்கு (1080x1920) ஏற்றவாறு சரியாக Crop & Resize செய்தல்
        w, h = clip.size
        scale = max(target_w / w, target_h / h)
        clip = clip.resize(scale)
        
        new_w, new_h = clip.size
        x_center = new_w / 2
        y_center = new_h / 2
        clip = clip.crop(
            x1=x_center - target_w / 2,
            y1=y_center - target_h / 2,
            x2=x_center + target_w / 2,
            y2=y_center + target_h / 2
        )
        processed_clips.append(clip)
        
    final_video = concatenate_videoclips(processed_clips, method="compose")
    total_duration = final_video.duration
    
    bgm_file = get_background_music()
    if bgm_file and os.path.exists(bgm_file):
        bgm = AudioFileClip(bgm_file).volumex(0.85)
        if bgm.duration < total_duration:
            loops = int(total_duration // bgm.duration) + 1
            bgm = concatenate_audioclips([bgm] * loops)
        bgm = bgm.subclip(0, total_duration).audio_fadein(1.0).audio_fadeout(1.5)
        final_video = final_video.set_audio(bgm)
        
    final_video.write_videofile(output_path, fps=30, codec="libx264", audio_codec="aac")

if __name__ == "__main__":
    print("Creating animal comedy mini-story...")
    story = generate_animal_story()
    print("Story Title:", story.get("story_title"))
    print("Scenes:", story.get("scenes"))
    
    print("Downloading HD animal clips...")
    clips = download_animal_clips(story["scenes"])
    
    print("Building full-screen animal short...")
    build_animal_short(clips)
    print("Done! Saved as final_short.mp4")
