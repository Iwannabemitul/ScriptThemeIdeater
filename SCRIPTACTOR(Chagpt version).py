import os
import sys
from openai import OpenAI

# 1. Initialize the client (It automatically looks for an environment variable named OPENAI_API_KEY)
client = OpenAI()

def get_mock_youtube_data(input_target):
    """
    Placeholder function. Later, this is where your YouTube API and 
    transcript-ripper code will live to fetch the real scripts.
    """
    print(f"\n[SYSTEM] Fetching and processing data for: '{input_target}'...")
    
    # Simulating what our YouTube extraction layer will eventually feed the AI
    mock_payload = (
        "Channel: TechReviewer X\n"
        "Top Video Theme: High-pacing, visual storytelling, extreme retention hooks.\n"
        "Core Script Formula: Starts with a 5-second anti-climax, uses 3 distinct story acts, "
        "and finishes with a recursive loop back to the intro."
    )
    return mock_payload

def run_brainstorm_session():
    print("================================================================")
    print("Welcome to the YouTube Strategy Chatbot.")
    print("================================================================\n")
    
    # 2. Ask the user for the YouTuber name or link first
    user_target = input("Enter a YouTuber name or Video Link to begin: ")
    
    # Fetch the data (currently mocked)
    yt_data_payload = get_mock_youtube_data(user_target)
    
    # 3. Initialize the Chat Memory (The Message Array)
    # The 'system' instruction tells the AI how to behave.
    # The first 'user' prompt injects the heavy YouTube script data immediately.
    conversation_history = [
        {
            "role": "system", 
            "content": "You are an elite YouTube strategist and creative director. Your job is to help the user brainstorm viral video ideas based on the provided competitor channel data, scripts, and target audience hooks."
        },
        {
            "role": "user", 
            "content": f"Here is the data from the channel I want to model my strategy after:\n\n{yt_data_payload}\n\nAnalyze this data, give me a quick 2-sentence summary of their winning formula, and ask me what topic I want to brainstorm today."
        }
    ]
    
    # 4. The First Turn: Trigger the initial AI analysis
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini", # Using mini for lightning-fast, budget-friendly iterations
            messages=conversation_history
        )
        
        ai_reply = response.choices[0].message.content
        print(f"\nAI Strategist: {ai_reply}\n")
        
        # Save the AI's response to the memory array
        conversation_history.append({"role": "assistant", "content": ai_reply})
        
    except Exception as e:
        print(f"Error communicating with OpenAI: {e}")
        sys.exit(1)
        
    # 5. The Active Chat Loop (Shifting to normal conversation)
    print("--- Conversation Active (Type 'exit' to quit) ---")
    while True:
        user_message = input("You: ")
        
        if user_message.lower() == 'exit':
            print("Session ended. Go make some viral videos!")
            break
            
        if not user_message.strip():
            continue
            
        # Append what you said to the memory
        conversation_history.append({"role": "user", "content": user_message})
        
        # Send the ENTIRE history back to OpenAI
        response = client.chat.create(
            model="gpt-4o-mini",
            messages=conversation_history
        )
        
        ai_reply = response.choices[0].message.content
        print(f"\nAI Strategist: {ai_reply}\n")
        
        # Append what the AI said to the memory
        conversation_history.append({"role": "assistant", "content": ai_reply})

if __name__ == "__main__":
    # Ensure you have run: pip install openai
    # And set your key: setx OPENAI_API_KEY "your-key-here" (Windows)
    run_brainstorm_session()