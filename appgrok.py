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
            url = f"https://www.youtube.com/watch?v={vid_id}" 
            
            try:
                transcript_list = YouTubeTranscriptApi.get_transcript(vid_id)
                script = " ".join([t['text'] for t in transcript_list])
            except Exception:
                script = f"[Transcript Unavailable. Fallback Box Data: {desc}]"
            
            extracted_videos.append({"title": title, "url": url, "script": script})
            
        return extracted_videos, None
    except Exception as e:
        return None, f"API Error: {e}"

# ==========================================
# 4. STATE MANAGEMENT (CHAT-FIRST)
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "🎥 **Welcome to The Viral Strategist AI!**\n\nTo begin, type the name of any **YouTuber** you want to dissect below. (Or just tell me your interests/niche, and I'll suggest some top creators!)"}
    ]
if "is_initialized" not in st.session_state:
    st.session_state.is_initialized = False
if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = (
        "You are an elite, highly logical YouTube strategist. Your layout MUST be highly scannable and visually clean. "
        "Avoid heavy block paragraphs. Always use clear Markdown tables for deep data breakdowns, clean bolding, emojis for visual breaks, "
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
if prompt := st.chat_input("Type a YouTuber's name, or chat with the AI..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    with st.chat_message("assistant"):
        # --- PHASE 1: NOT YET INITIALIZED WITH A CHANNEL ---
        if not st.session_state.is_initialized:
            
            with st.spinner("Analyzing your request..."):
                # DYNAMIC ROUTING AGENT
                routing_prompt = (
                    "You are a routing agent. Look at the user's message. "
                    "Are they explicitly naming a YouTube channel they want to analyze right now? "
                    "If YES, extract and reply with ONLY the exact channel name. "
                    "If NO (e.g., they are asking for recommendations, chatting, or asking questions), reply with EXACTLY 'NO_CHANNEL'."
                )
                intent_check = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": routing_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1
                ).choices[0].message.content.strip()

            if intent_check == "NO_CHANNEL":
                # --- NEW DYNAMIC FALLBACK: Respond to exactly what they asked ---
                fallback_prompt = (
                    f"The user just said: '{prompt}'\n\n"
                    "They haven't picked a channel to analyze yet. Act as a friendly YouTube Strategist helping them out. "
                    "Directly answer their request. If they asked for specific types of creators (e.g., 'Indian YouTubers', 'Gaming'), "
                    "give them 3-5 highly accurate recommendations. Keep it engaging and ask them which one they want to analyze."
                )
                try:
                    reply = client.chat.completions.create(
                        model="llama-3.3-70b-versatile", 
                        messages=[{"role": "system", "content": st.session_state.system_prompt}, {"role": "user", "content": fallback_prompt}]
                    ).choices[0].message.content
                    
                    st.markdown(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                except Exception as e:
                    st.error(f"Groq Engine Error: {e}")
                
                st.stop() # Wait for them to pick one!
            
            # --- PHASE 2: CHANNEL SELECTED, COMMENCE SCRAPING ---
            target_channel = intent_check
            with st.spinner(f"Scraping script assets for top 3 videos from '{target_channel}'..."):
                videos, error = get_real_youtube_data(target_channel)
                
                if error or not videos:
                    err_msg = f"❌ Couldn't pull data for '{target_channel}'. Please double check spelling or try another creator."
                    st.markdown(err_msg)
                    st.session_state.messages.append({"role": "assistant", "content": err_msg})
                    st.session_state.messages.pop(-2)
                    st.stop()
                
                payload = ""
                for idx, v in enumerate(videos, start=1):
                    payload += f"=== VIDEO #{idx} ===\nTitle: {v['title']}\nURL: {v['url']}\nScript/Context: {v['script']}\n\n"
                
                ai_instruction = (
                    f"Analyze the channel '{target_channel}'. Here are the scripts and content frameworks for their top 3 viral videos:\n{payload}\n\n"
                    "Please execute the following EXACTLY in this order:\n"
                    "1. **Video Breakdowns**: For each of the 3 videos, output its Title as a clickable Markdown link (e.g., [Title](URL)). Directly beneath each link, provide a short, punchy summary of the core insights and psychological strategies extracted from its script.\n"
                    "2. **Comparative Strategy Table**: After the 3 summaries, create a comprehensive **Markdown Table** contrasting Video #1, Video #2, and Video #3 across three core metrics: 'Opening Hook Pattern', 'Script Pacing Shift', and 'Retention Trick Used'.\n"
                    "3. **Actionable Pitches**: Pitch **3 new, trending or hyper-niche video ideas** directly inspired by these structural mechanisms that I can use for my own channel.\n"
                    "4. **Closing Question**: Conclude with a clean, friendly question asking if I have any specific **budget, device, or production constraints** so we can refine these 3 ideas. Let me know that I can also ask to completely change the concepts if I don't like them!"
                )
                
                api_messages = [
                    {"role": "system", "content": st.session_state.system_prompt},
                    {"role": "user", "content": ai_instruction}
                ]
                st.session_state.is_initialized = True
                
        else:
            # --- PHASE 3: ONGOING BRAINSTORMING ---
            # If the user gives different instructions (e.g., "I don't like these ideas, give me 3 more"), 
            # it seamlessly drops into this block with the full memory intact.
            api_messages = [{"role": "system", "content": st.session_state.system_prompt}]
            api_messages.extend([{"role": m["role"], "content": m["content"]} for m in st.session_state.messages])
        
        # --- FINAL INFERENCE CALL ---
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