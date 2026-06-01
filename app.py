import os
import streamlit as st
from google import genai
from google.genai import types

# 1. Page Configuration & Styling.
st.set_page_config(page_title="Interactive Lesson", page_icon="🎓", layout="centered")

# 2. Securely Retrieve API Key.
# First looks for Streamlit Cloud secrets, then falls back to local environment variables.
api_key = st.secrets.get("GEMINI_API_KEY", os.environ.get("GEMINI_API_KEY"))

if not api_key:
    st.error("🔒 Configuration Error: API Key not found. Please set the GEMINI_API_KEY.")
    st.stop()

# 3. Cache and Load Your Lesson Instructions.
@st.cache_data
def load_lesson_markdown(filepath="lesson.md"):
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    else:
        st.error(f"❌ '{filepath}' file not found. Please place it in the same directory.")
        st.stop()

# Load instructions to pass as the foundational AI behavior.
lesson_instructions = load_lesson_markdown()

# 4. Initialize Gemini Client & Chat Session.
client = genai.Client(api_key=api_key)

# We use gemini-3.5-flash as it is the standard, low-latency, cost-efficient model.
if "chat_session" not in st.session_state:
    st.session_state.chat_session = client.chats.create(
        model="gemini-3.5-flash",
        config=types.GenerateContentConfig(
            system_instruction=lesson_instructions,
            temperature=0.7,
        )
    )

# Track the message logs specifically for rendering on the screen.
if "messages" not in st.session_state:
    st.session_state.messages = []

# 5. Build the UI Layout.
st.title("🎓 Interactive Lesson Environment")
st.caption("Student Mode • No Login Required • Token usage managed by instructor.")
st.markdown("---")

# Render existing chat logs across user interactions.
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 6. Automatic Prime or First Turn Trigger.
# If the chat is completely fresh, automatically trigger the "begin" event.
if len(st.session_state.messages) == 0:
    with st.chat_message("assistant"):
        with st.spinner("Initializing lesson rules..."):
            # Sends the hidden keyword your prompt expects to kickstart the activity.
            response = st.session_state.chat_session.send_message("begin following the instructions.")
            st.markdown(response.text)
            st.session_state.messages.append({"role": "assistant", "content": response.text})

# 7. Listen for Student Chat Inputs.
if student_input := st.chat_input("Type your answer or question here..."):
    # Display student's entry
    with st.chat_message("user"):
        st.markdown(student_input)
    st.session_state.messages.append({"role": "user", "content": student_input})

    # Generate and stream the instructor's guided response.
    with st.chat_message("assistant"):
        with st.spinner("Instructor is thinking..."):
            response = st.session_state.chat_session.send_message(student_input)
            st.markdown(response.text)
            st.session_state.messages.append({"role": "assistant", "content": response.text})