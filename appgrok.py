import os
import streamlit as st
from groq import Groq
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================
st.set_page_config(page_title="Viral Strategist AI", page_icon="🎥", layout="wide")

# ==========================================
# 2. SECRETS & CLIENT INITIALIZATION
# ==========================================
groq_key = os.environ.get("GROQ_API_KEY")
yt_key = os.environ.get("YOUTUBE_API_KEY")

if not groq_key or not yt_key:
    st.error("⚠️ Missing API Keys! Please ensure both GROQ_API_KEY and YOUTUBE_API_KEY are exported in your terminal.")
    st.stop()

@st.cache_resource
def get_groq_client():
    return Groq(api_key=groq_key)

client = get_groq_client()
youtube = build('youtube', 'v3', developerKey=yt_key)

# ==========================================
# 3. DATA EXTRACTION LOGIC
# ==========================================
def get_real_youtube_data(channel_name):
    try:
        search_response = youtube.search().list(q=channel_name, type='channel', part='id', maxResults=1).execute()
        if not search_response['items']:
            return None, "Channel not found."
        
        channel_id = search_response['items'][0]['id']['channelId']
        video_response = youtube.search().list(channelId=channel_id, type='video', part='id,snippet', order='viewCount', maxResults=3).execute()
        
        extracted_videos = []
        for vid in video_response['items']:
            vid_id = vid['id']['videoId']
            title = vid['snippet']['title']
            desc = vid['snippet']['description']
            try:
                transcript_list = YouTubeTranscriptApi.get_transcript(vid_id)
                script = " ".join([t['text'] for t in transcript_list])
            except Exception:
                script = f"[Transcript Unavailable. Fallback Box Data: {desc}]"
            
            extracted_videos.append({"title": title, "script": script})
            
        return extracted_videos, None
    except Exception as e:
        return None, f"API Error: {e}"

# ==========================================
# 4. STATE MANAGEMENT (CHAT-FIRST)
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "🎥 **Welcome to The Viral Strategist AI!**\n\nTo begin, type the name of any **YouTuber** you want to dissect below."}
    ]
if "is_initialized" not in st.session_state:
    st.session_state.is_initialized = False
if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = (
        "You are an elite, highly logical YouTube strategist. Your layout MUST be highly scannable and visually clean. "
        "Avoid heavy block paragraphs. Always use clear Markdown tables for deep data breakdowns, clean bolding, "
        "and structured bullet points for creative pitches. Keep execution frameworks highly pragmatic."
    )

# ==========================================
# 5. UI LAYOUT
# ==========================================
st.title("🎥 The Viral Strategist AI")

with st.sidebar:
    st.markdown("### ⚙️ Controls")
    if st.button("🔄 Start Fresh", use_container_width=True):
        st.session_state.clear()
        st.rerun()

# Render Chat History
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ==========================================
# 6. CORE CHAT LOOP & LOGIC
# ==========================================
if prompt := st.chat_input("Type a YouTuber's name, or reply to the AI..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    with st.chat_message("assistant"):
        if not st.session_state.is_initialized:
            with st.spinner(f"Scraping script assets for top 3 videos from '{prompt}'..."):
                videos, error = get_real_youtube_data(prompt)
                
                if error or not videos:
                    err_msg = f"❌ Couldn't pull data for '{prompt}'. Please double check spelling or try another creator."
                    st.markdown(err_msg)
                    st.session_state.messages.append({"role": "assistant", "content": err_msg})
                    st.session_state.messages.pop(-2)
                    st.stop()
                
                # Bundle performance metrics for all 3 top-tier videos
                payload = ""
                for idx, v in enumerate(videos, start=1):
                    payload += f"=== VIDEO #{idx} ===\nTitle: {v['title']}\nScript/Context: {v['script']}\n\n"
                
                # Rigid prompt targeting multi-video engagement structures
                ai_instruction = (
                    f"Analyze the channel '{prompt}'. Here are the scripts and content frameworks for their top 3 viral videos:\n{payload}\n\n"
                    "Please execute the following exactly:\n"
                    "1. Break down what they did to capture attention across all three videos. You MUST create a single comprehensive **Markdown Table** contrasting Video #1, Video #2, and Video #3 across three core metrics: 'Opening Hook Pattern', 'Script Pacing Shift', and 'Retention Trick Used'.\n"
                    "2. Automatically pitch **3 new, trending or hyper-niche video ideas** directly inspired by these structural mechanisms that I can use for my own channel.\n"
                    "3. Conclude with a clean, friendly question asking if I have any specific **budget, device, or production constraints** so we can optimize these 3 ideas for my personal setup."
                )
                
                api_messages = [
                    {"role": "system", "content": st.session_state.system_prompt},
                    {"role": "user", "content": ai_instruction}
                ]
                st.session_state.is_initialized = True
                
        else:
            api_messages = [{"role": "system", "content": st.session_state.system_prompt}]
            api_messages.extend([{"role": m["role"], "content": m["content"]} for m in st.session_state.messages])
        
        try:
            completion = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=api_messages
            )
            response_text = completion.choices[0].message.content
            st.markdown(response_text)
            st.session_state.messages.append({"role": "assistant", "content": response_text})
            
        except Exception as e:
            st.error(f"Groq Engine Error: {e}")