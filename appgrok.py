import os
import streamlit as st
from groq import Groq
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================
st.set_page_config(page_title="Viral Strategist AI", page_icon="🎥", layout="wide")
st.title("🎥 The Viral Strategist AI (Groq-Powered)")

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
            return "Error: Channel not found."
        
        channel_id = search_response['items'][0]['id']['channelId']
        video_response = youtube.search().list(channelId=channel_id, type='video', part='id,snippet', order='viewCount', maxResults=3).execute()
        
        payload = f"Target Channel: {channel_name}\n\n"
        for vid in video_response['items']:
            vid_id = vid['id']['videoId']
            title = vid['snippet']['title']
            desc = vid['snippet']['description']
            
            try:
                transcript_list = YouTubeTranscriptApi.get_transcript(vid_id)
                script = " ".join([t['text'] for t in transcript_list])
            except Exception:
                script = f"[Transcript Unavailable. Fallback Data: {desc}]"
            
            payload += f"--- VIDEO TITLE: {title} ---\nDATA: {script}\n\n"
        return payload
    except Exception as e:
        return f"Error fetching YouTube Data: {e}"

# ==========================================
# 4. STATE MANAGEMENT
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = []
if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = ""
if "is_initialized" not in st.session_state:
    st.session_state.is_initialized = False

# ==========================================
# 5. SIDEBAR UI
# ==========================================
with st.sidebar:
    st.header("⚙️ Strategy Setup")
    target_channel = st.text_input("Target YouTuber", placeholder="e.g., MrBeast")
    user_resources = st.text_area("Your Constraints", placeholder="e.g., Laptop only, zero budget.")
    
    if st.button("Initialize Brainstorming"):
        if not target_channel or not user_resources:
            st.warning("Please fill in both fields before initializing.")
        else:
            with st.spinner(f"Scraping data for {target_channel}..."):
                payload = get_real_youtube_data(target_channel)
                
                st.session_state.system_prompt = (
                    "You are an elite, pragmatic YouTube strategist. Help the user brainstorm viral video ideas "
                    "based on competitor channel data. Scale the execution to fit the user's actual budget and resources. "
                    "Give raw, actionable advice."
                )
                
                init_prompt = (
                    f"Competitor data: \n{payload}\n\n"
                    f"My constraints: {user_resources}\n\n"
                    f"Analyze their winning formula in 2 sentences, and ask what specific topic I want to brainstorm."
                )
                
                st.session_state.messages = []
                st.session_state.is_initialized = True
                
                try:
                    completion = client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[
                            {"role": "system", "content": st.session_state.system_prompt},
                            {"role": "user", "content": init_prompt}
                        ]
                    )
                    response_text = completion.choices[0].message.content
                    st.session_state.messages.append({"role": "assistant", "content": response_text})
                except Exception as e:
                    st.error(f"Groq API Error: {e}")

# ==========================================
# 6. MAIN CHAT INTERFACE
# ==========================================
if not st.session_state.is_initialized:
    st.info("👈 Enter a YouTuber and your constraints in the sidebar, then click 'Initialize Brainstorming'.")
else:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Type your idea here..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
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
                st.error(f"Groq API Error: {e}")