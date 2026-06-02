import os
import sys
import streamlit as st
from google import genai
from google.genai import types
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi

# ==========================================
# 1. INITIALIZE CLIENTS (CACHED)
# ==========================================
@st.cache_resource
def get_gemini_client():
    return genai.Client()

# Initialize Client
client = get_gemini_client()

# YouTube Data API Client
yt_api_key = os.environ.get("YOUTUBE_API_KEY")
if not yt_api_key:
    st.error("⚠️ YOUTUBE_API_KEY missing! Set it in your terminal before running.")
    st.stop()

youtube = build('youtube', 'v3', developerKey=yt_api_key)

# ==========================================
# 2. DATA EXTRACTION LAYER
# ==========================================
def get_real_youtube_data(channel_name):
    try:
        search_response = youtube.search().list(
            q=channel_name, type='channel', part='id', maxResults=1
        ).execute()
        
        if not search_response['items']:
            return "Error: Channel not found."
            
        channel_id = search_response['items'][0]['id']['channelId']
        video_response = youtube.search().list(
            channelId=channel_id, type='video', part='id,snippet', 
            order='viewCount', maxResults=3
        ).execute()
        
        payload = f"Target Channel: {channel_name}\n\n"
        for vid in video_response['items']:
            vid_id = vid['id']['videoId']
            title = vid['snippet']['title']
            description = vid['snippet']['description']
            try:
                transcript_list = YouTubeTranscriptApi.get_transcript(vid_id)
                script = " ".join([t['text'] for t in transcript_list])
            except Exception:
                script = f"[Transcript Unavailable. Fallback: {description}]"
            payload += f"--- VIDEO TITLE: {title} ---\nDATA: {script}\n\n"
        return payload
    except Exception as e:
        return f"Error fetching YouTube Data: {e}"

# ==========================================
# 3. STREAMLIT UI & CHAT LOOP
# ==========================================
st.set_page_config(page_title="Viral Strategist AI", layout="wide")
st.title("🎥 The Viral Strategist AI")

# State Management
if "chat_session" not in st.session_state:
    st.session_state.chat_session = None
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("⚙️ Strategy Setup")
    target_channel = st.text_input("Target YouTuber")
    user_resources = st.text_area("Your Constraints", placeholder="e.g., Laptop only, zero budget.")
    
    if st.button("Initialize Brainstorming"):
        st.session_state.messages = []
        payload = get_real_youtube_data(target_channel)
        
        system_instruction = (
            "You are an elite, pragmatic YouTube strategist. Extract psychological hooks from competitor data "
            "but scale execution strictly to user constraints. Suggest zero-budget, grassroots-friendly, "
            "but high-impact narrative structures. Be realistic."
        )
        
        st.session_state.chat_session = client.chats.create(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(system_instruction=system_instruction, temperature=0.7)
        )
        
        init_prompt = f"Data:\n{payload}\n\nConstraints: {user_resources}\n\nSummarize the formula and ask what to brainstorm."
        response = st.session_state.chat_session.send_message(init_prompt)
        st.session_state.messages.append({"role": "assistant", "content": response.text})

# Render Chat
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Type your idea here..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        response = st.session_state.chat_session.send_message(prompt)
        st.markdown(response.text)
        st.session_state.messages.append({"role": "assistant", "content": response.text})