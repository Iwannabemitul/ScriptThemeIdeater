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
# 3. DATA EXTRACTION LOGIC (STRUCTURED)
# ==========================================
def get_real_youtube_data(channel_name):
    try:
        # Find Channel ID
        search_response = youtube.search().list(q=channel_name, type='channel', part='id', maxResults=1).execute()
        if not search_response['items']:
            return None, "Error: Channel not found."
        
        channel_id = search_response['items'][0]['id']['channelId']
        
        # Get Top 3 Videos sorted by view count
        video_response = youtube.search().list(
            channelId=channel_id, 
            type='video', 
            part='id,snippet', 
            order='viewCount', 
            maxResults=3
        ).execute()
        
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
        return None, f"Error fetching YouTube Data: {e}"

# ==========================================
# 4. STATE MANAGEMENT (MEMORY)
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = []
if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = ""
if "is_initialized" not in st.session_state:
    st.session_state.is_initialized = False
if "current_target" not in st.session_state:
    st.session_state.current_target = ""
if "current_constraints" not in st.session_state:
    st.session_state.current_constraints = ""

# ==========================================
# 5. MAIN USER INTERFACE FLOW
# ==========================================
if not st.session_state.is_initialized:
    # --- STEP 1: CENTRALISED USER-FRIENDLY SETUP SCREEN ---
    st.title("🎥 The Viral Strategist AI")
    st.markdown("Transform high-performing competitor formats into actionable, low-budget script ideas.")
    st.write("---")
    
    # Clean main panel form layout
    col1, col2 = st.columns([1, 1], gap="large")
    
    with col1:
        st.subheader("🎯 Target Creator")
        target_channel = st.text_input(
            "Which YouTuber are we analyzing?", 
            placeholder="e.g., MrBeast, MKBHD, Cleo Abram",
            label_visibility="collapsed"
        )
        
    with col2:
        st.subheader("⚙️ Your Execution Constraints")
        user_resources = st.text_area(
            "What are your absolute resource limits?", 
            placeholder="e.g., Laptop only, 0 budget, solo creator, filming in my bedroom.",
            label_visibility="collapsed"
        )
        
    st.write("")
    if st.button("🔥 Initialize Strategy Brainstorm", use_container_width=True):
        if not target_channel or not user_resources:
            st.warning("Please fill in both the target YouTuber and your constraints to begin.")
        else:
            with st.spinner(f"Scraping and analyzing performance assets for {target_channel}..."):
                videos, error = get_real_youtube_data(target_channel)
                
                if error:
                    st.error(error)
                elif not videos:
                    st.error("No video assets could be recovered for this channel name.")
                else:
                    # Stash configurations in state
                    st.session_state.current_target = target_channel
                    st.session_state.current_constraints = user_resources
                    
                    # Track top trending item explicitly
                    top_trending = videos[0]
                    supporting_context = videos[1:]
                    
                    # Compile context data payload
                    payload = f"=== #1 TOP TRENDING VIRAL VIDEO ===\nTitle: {top_trending['title']}\nScript/Data: {top_trending['script']}\n\n"
                    payload += "=== OTHER HIGH-PERFORMING COMPREHENSIVE VIDEOS ===\n"
                    for idx, v in enumerate(supporting_context, start=2):
                        payload += f"Video #{idx} Title: {v['title']}\nScript/Data: {v['script']}\n\n"
                    
                    # System Directive Rules
                    st.session_state.system_prompt = (
                        "You are an elite, highly logical YouTube strategist. Your job is to dissect competitor frameworks "
                        "and reverse-engineer them into actionable script themes that perfectly match the user's budget constraints."
                    )
                    
                    # Construct specific directive to focus on Trending Video #1
                    init_prompt = (
                        f"Here is the retrieved performance data for the channel:\n{payload}\n\n"
                        f"Here are my actual hardware/budget constraints:\n{user_resources}\n\n"
                        f"CRITICAL INSTRUCTIONS:\n"
                        f"1. Start your response by explicitly featuring and discussing the #1 TOP TRENDING VIRAL VIDEO: '{top_trending['title']}'. "
                        f"Break down its exact opening hook pattern, structural pacing, and psychological triggers revealed in the script data.\n"
                        f"2. Explain rawly and honestly how this exact psychological framework can be scaled down into a layout matching my constraints.\n"
                        f"3. Conclude by asking me what specific niche, theme, or concept I want to map out right now."
                    )
                    
                    # Execute Groq Inference
                    try:
                        completion = client.chat.completions.create(
                            model="llama-3.3-70b-versatile",
                            messages=[
                                {"role": "system", "content": st.session_state.system_prompt},
                                {"role": "user", "content": init_prompt}
                            ]
                        )
                        st.session_state.messages.append({"role": "assistant", "content": completion.choices[0].message.content})
                        st.session_state.is_initialized = True
                        st.rerun()
                    except Exception as e:
                        st.error(f"Groq Engine Connection Error: {e}")

else:
    # --- STEP 2: ACTIVE PRODUCTION WORKSPACE ---
    st.title(f"🎥 Strategy Board: {st.session_state.current_target}")
    
    # Sidebar transitions into a subtle configuration manager & reset utility
    with st.sidebar:
        st.subheader("📊 Session Details")
        st.markdown(f"**Target Creator:**\n`{st.session_state.current_target}`")
        st.markdown(f"**Current Constraints:**\n*{st.session_state.current_constraints}*")
        st.write("---")
        if st.button("🔄 Clear & Analyze New Channel", use_container_width=True):
            st.session_state.is_initialized = False
            st.session_state.messages = []
            st.session_state.current_target = ""
            st.session_state.current_constraints = ""
            st.rerun()

    # Main area cleanly renders the message stream
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Streamlined Chat Input Loop
    if prompt := st.chat_input("Type your script ideas or follow-up topics here..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            # Maintain total historical consistency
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
                st.error(f"Groq Engine Connection Error: {e}")