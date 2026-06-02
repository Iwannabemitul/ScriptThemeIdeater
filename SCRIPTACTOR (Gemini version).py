import os
import sys
from google import genai
from google.genai import types
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi

# ==========================================
# 1. INITIALIZE CLIENTS & API KEYS
# ==========================================

# Gemini Client (Automatically uses GEMINI_API_KEY from environment)
client = genai.Client() 

# YouTube Data API Client
yt_api_key = os.environ.get("YOUTUBE_API_KEY")
if not yt_api_key:
    print("\n[ERROR] YOUTUBE_API_KEY environment variable not set!")
    print("Run: export YOUTUBE_API_KEY='your_key' in the terminal.")
    sys.exit(1)

youtube = build('youtube', 'v3', developerKey=yt_api_key)

# ==========================================
# 2. DATA EXTRACTION LAYER (THE "HANDS")
# ==========================================

def get_real_youtube_data(channel_name):
    """Fetches top 3 videos, rips transcripts, and falls back to descriptions if needed."""
    print(f"\n[SYSTEM] Connecting to YouTube API for: '{channel_name}'...")
    
    try:
        # Step A: Find the Channel ID
        search_response = youtube.search().list(
            q=channel_name, type='channel', part='id', maxResults=1
        ).execute()
        
        if not search_response['items']:
            return "Error: Channel not found."
            
        channel_id = search_response['items'][0]['id']['channelId']
        
        # Step B: Get Top 3 Viral Videos
        print("[SYSTEM] Fetching their top 3 viral videos...")
        video_response = youtube.search().list(
            channelId=channel_id, type='video', part='id,snippet', 
            order='viewCount', maxResults=3
        ).execute()
        
        # Step C: Rip Transcripts and Compile Payload
        payload = f"Target Channel: {channel_name}\n\n"
        
        for vid in video_response['items']:
            vid_id = vid['id']['videoId']
            title = vid['snippet']['title']
            description = vid['snippet']['description'] # Fallback data
            
            print(f"[SYSTEM] Extracting data for: {title}...")
            
            try:
                # Attempt to fetch the hidden transcript
                transcript_list = YouTubeTranscriptApi.get_transcript(vid_id)
                script = " ".join([t['text'] for t in transcript_list])
            except Exception:
                # Fallback to the description if the transcript is disabled/unavailable
                script = f"[Transcript Unavailable. Fallback Description Data: {description}]"
            
            # Append this video's data to the massive prompt
            payload += f"--- VIDEO TITLE: {title} ---\nDATA: {script}\n\n"
            
        print("[SYSTEM] Data extraction complete. Handing over to AI Brain...\n")
        return payload
        
    except Exception as e:
        return f"Error fetching YouTube Data: {e}"

# ==========================================
# 3. AI CHAT LOOP LAYER (THE "BRAIN")
# ==========================================

def run_brainstorm_session():
    print("================================================================")
    print("Welcome to the YouTube Strategy Chatbot (Production Version)")
    print("================================================================\n")
    
    # User Inputs
    user_target = input("Enter a YouTuber name to begin: ")
    user_resources = input("What is your budget or resource constraint? (e.g., 'Zero budget, local society cleanup'): ")
    
    # Trigger the LIVE extraction pipeline
    yt_data_payload = get_real_youtube_data(user_target)
    
    if "Error" in yt_data_payload:
        print(yt_data_payload)
        sys.exit(1)
        
    # Set the AI's core behavior and psychological rule set
    system_instruction = (
        "You are an elite, highly pragmatic YouTube strategist. Your job is to help the user brainstorm viral video ideas "
        "based on competitor channel data. "
        "CRITICAL RULE: Extract the psychological hooks, pacing, and narrative structure of the target YouTuber, "
        "but heavily scale the execution to fit the user's actual budget, location, and resources. "
        "If a user says they have zero budget or are doing a local community project, do NOT suggest million-dollar stunts. "
        "Instead, adapt the YouTuber's formula (e.g., gamification, clear goals, visual contrast, ticking clocks) "
        "into a compelling, zero-budget, grassroots narrative. Give raw, actionable, realistic advice."
    )
    
    # Initialize the ongoing Chat Memory
    chat = client.chats.create(
        model="gemini-2.5-flash", 
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.7 
        )
    )
    
    # The initial payload sent to the AI
    initial_prompt = (
        f"Here is the data from the channel I want to model my strategy after:\n\n{yt_data_payload}\n\n"
        f"Here are my actual real-world constraints for this project: {user_resources}\n\n"
        f"Analyze the channel data, give me a quick 2-sentence summary of their winning formula, "
        f"and ask me what specific topic I want to brainstorm today that fits strictly WITHIN my constraints."
    )
    
    try:
        response = chat.send_message(initial_prompt)
        print(f"AI Strategist: {response.text}\n")
    except Exception as e:
        print(f"Error communicating with Gemini: {e}")
        sys.exit(1)
        
    # The Active Conversation Loop
    print("--- Conversation Active (Type 'exit' to quit) ---")
    while True:
        user_message = input("You: ")
        
        if user_message.lower() == 'exit':
            print("Session ended. Go make some viral videos!")
            break
            
        if not user_message.strip():
            continue
            
        response = chat.send_message(user_message)
        print(f"\nAI Strategist: {response.text}\n")

if __name__ == "__main__":
    run_brainstorm_session()