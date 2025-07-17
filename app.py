import gradio as gr
import os
import requests
import json
import datetime
import numpy as np
from openai import OpenAI
from TTS.api import TTS
import sounddevice as sd
from vosk import Model, KaldiRecognizer
import wave

# --- 1. CONFIGURATION ---
# Ensure the /audio folder exists
AUDIO_DIR = "audio"
os.makedirs(AUDIO_DIR, exist_ok=True)

# Ollama settings
OLLAMA_MODEL = 'gemma-3' # Or mistral, gemma:2b
OLLAMA_CLIENT = OpenAI(
    base_url='http://localhost:11434/v1',
    api_key='ollama' # required, but unused
)

# Vosk Speech-to-Text settings (ensure you downloaded the model)
# Download from: https://alphacephei.com/vosk/models/vosk-model-small-ar-0.22.zip
VOSK_MODEL_PATH = "vosk-model-small-ar-tn-0.1-linto" 
if not os.path.exists(VOSK_MODEL_PATH):
    print(f"ERROR: Vosk model not found at '{VOSK_MODEL_PATH}'")
    print("Please download the Arabic model from https://alphacephei.com/vosk/models and unzip it here.")
    # Fallback to English for basic functionality if Arabic is missing
    VOSK_MODEL_PATH = "vosk-model-small-en-us-0.15" 
    if not os.path.exists(VOSK_MODEL_PATH):
        print(f"ERROR: English fallback Vosk model not found at '{VOSK_MODEL_PATH}'.")
        print("Please download it. The app may not work correctly.")
        vosk_model = None
    else:
        vosk_model = Model(VOSK_MODEL_PATH)
else:
    vosk_model = Model(VOSK_MODEL_PATH)

# Coqui Text-to-Speech settings
print("Loading TTS models... This may take a moment.")
# We load one high-quality multilingual model to handle all languages.
# This is more efficient on memory.
tts_model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cuda")
print("TTS models loaded.")

# Character configuration
CHARACTERS = {
    "🧓 Cheikh Bouamama": {
        "prompt_file": "characters/cheikh_bouamama.txt",
        "tts_model": "Arabic",
        "voice_file": "character_voices/cheikh_bouamama_voice.wav",
        "emoji": "🧓"
    },
    "👩 Fatma l'Moudjahida": {
        "prompt_file": "characters/fatma_moudjahida.txt",
        "tts_model": "Arabic",
        "voice_file": "character_voices/fatma_moudjahida_voice.wav",
        "emoji": "👩"
    },
    "👨‍💻 Zaki the Coder": {
        "prompt_file": "characters/zaki_the_coder.txt",
        "tts_model": "Arabic",
        "voice_file": "character_voices/zaki_the_coder_voice.wav",
        "emoji": "👨‍💻"
    },
    "👩‍🎓 Emma the Intern": {
        "prompt_file": "characters/emma_intern.txt",
        "tts_model": "English",
        "voice_file": "character_voices/emma_intern_voice.wav",
        "emoji": "👩‍🎓"
    },
    "🤖 Sensei Bot": {
        "prompt_file": "characters/sensei_bot.txt",
        "tts_model": "English",
        "voice_file": "character_voices/sensei_bot_voice.wav",
        "emoji": "🤖"
    }
}

# --- 2. CORE FUNCTIONS ---

def load_character_prompt(character_name):
    """Loads the system prompt for the selected character."""
    prompt_file = CHARACTERS[character_name]["prompt_file"]
    with open(prompt_file, 'r', encoding='utf-8') as f:
        return f.read()

def get_llm_response(user_input, character_name, history):
    """Generates a response from Ollama using the character's persona."""
    print(f"Getting LLM response for {character_name}...")
    system_prompt = load_character_prompt(character_name)
    
    # Create a clean history for the API call, excluding the last entry with `None`
    api_history = history[:-1]

    # Format history for the API
    messages = [{"role": "system", "content": system_prompt}]
    for user_msg, ai_msg in api_history:
        if user_msg: messages.append({"role": "user", "content": user_msg})
        if ai_msg: messages.append({"role": "assistant", "content": ai_msg})
    
    messages.append({"role": "user", "content": user_input})

    try:
        response = OLLAMA_CLIENT.chat.completions.create(
            model=OLLAMA_MODEL,
            messages=messages,
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Error calling Ollama: {e}")
        return "Sorry, I'm having trouble connecting to my brain (Ollama). Is it running?"


def synthesize_speech(text, character_name):
    """Converts text to speech and saves it as a WAV file."""
    print("Synthesizing speech...")
    
    config = CHARACTERS[character_name]
    language_code = "ar" if config["tts_model"] == "Arabic" else "en"
    voice_clip_path = config["voice_file"]

    if not os.path.exists(voice_clip_path):
        print(f"!!! WARNING: Voice clip not found at {voice_clip_path}. Using default voice.")
        # Fallback if a voice clip is missing
        voice_clip_path = "character_voices/emma_intern_voice.wav" if os.path.exists("character_voices/emma_intern_voice.wav") else None
        if not voice_clip_path:
             print("!!! ERROR: No fallback voice clip found. Cannot synthesize speech.")
             return None

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_char_name = character_name.split(" ")[1].lower() if " " in character_name else character_name.lower()
    output_filename = os.path.join(AUDIO_DIR, f"{safe_char_name}_{timestamp}.wav")
    
    try:
        # Pass the language code and the speaker's voice clip to the TTS function
        tts_model.tts_to_file(
            text=text, 
            file_path=output_filename, 
            speaker_wav=voice_clip_path, 
            language=language_code
        )
        print(f"Audio saved to {output_filename}")
        return output_filename
    except Exception as e:
        print(f"Error during TTS synthesis: {e}")
        return None

def transcribe_audio(audio_data):
    """Transcribes audio from the microphone using Vosk."""
    if vosk_model is None:
        return "Vosk model is not loaded. Please check configuration."
        
    print("Transcribing audio...")
    sample_rate, audio_numpy = audio_data
    
    # Ensure audio is 16-bit PCM
    if audio_numpy.dtype != np.int16:
        audio_numpy = (audio_numpy * 32767).astype(np.int16)

    rec = KaldiRecognizer(vosk_model, sample_rate)
    rec.AcceptWaveform(audio_numpy.tobytes())
    result = json.loads(rec.FinalResult())
    print(f"Transcription result: '{result['text']}'")
    return result['text']

# --- 3. GRADIO CHATBOT LOGIC ---

def chat_logic(user_text, user_audio, character_selection, chat_history_state):
    """Main logic handler for the Gradio interface."""
    user_input = ""
    # Prioritize audio input if it exists
    if user_audio is not None:
        transcribed_text = transcribe_audio(user_audio)
        if transcribed_text:
            user_input = transcribed_text
        else: # If transcription is empty, do nothing
             return chat_history_state, None, "", None
    elif user_text:
        user_input = user_text
    else: # If no input, do nothing
        return chat_history_state, None, "", None

    # Append user message to chat history
    chat_history_state.append((user_input, None))
    # Yield to show user message immediately
    yield chat_history_state, None, "", None 

    # Get AI response
    ai_response_text = get_llm_response(user_input, character_selection, chat_history_state)
    
    # Synthesize AI response to audio
    ai_audio_path = synthesize_speech(ai_response_text, character_selection)
    
    # Update chat history with AI response
    chat_history_state[-1] = (user_input, ai_response_text)
    
    # Yield final state
    yield chat_history_state, ai_audio_path, "", None

# --- 4. GRADIO UI DEFINITION ---

# Custom CSS for Algeria theme
css = """
body { font-family: 'Segoe UI', 'Tajawal', sans-serif; }
.gradio-container { background-color: #f0f2f6; }
.panel-header {
    background-color: #006233; /* Dark Green */
    color: white;
    padding: 10px;
    border-radius: 10px 10px 0 0;
    text-align: center;
}
.panel-footer { padding-top: 15px; }
.register-button {
    background-color: #D21034 !important; /* Red */
    color: white !important;
    font-weight: bold !important;
    border: none !important;
}
"""

with gr.Blocks(theme=gr.themes.Soft(), css=css) as app:
    # State to store the chat history
    chat_history = gr.State([])

    with gr.Column():
        # Header
        gr.Markdown(
            '# 🇩🇿 ركن الذكاء الاصطناعي - تعرف على شخصيات من العالم وسعيدة',
            elem_classes="panel-header"
        )

        with gr.Row():
            # Left Panel: Controls
            with gr.Column(scale=1):
                gr.Markdown("### 1. اختر الشخصية")
                character_dropdown = gr.Dropdown(
                    choices=list(CHARACTERS.keys()),
                    value=list(CHARACTERS.keys())[0],
                    label="Character Select"
                )
                
                gr.Markdown("### 2. تحدث أو اكتب")
                # Voice Input
                mic_input = gr.Audio(
                    sources=["microphone"],
                    type="numpy",
                    label="🎙️ اضغط للتسجيل الصوتي"
                )
                
                # Text Input
                text_input = gr.Textbox(
                    placeholder="...أو اكتب سؤالك هنا",
                    label="⌨️ إدخال نصي"
                )
                
                submit_btn = gr.Button("▶️ إرسال")
                
                gr.Markdown("---")
                
                # Course Registration Button
                gr.Button(
                    "📋 سجل في الدورة التدريبية لمدة أسبوعين!",
                    link="https://forms.gle/your-google-form-link-here", # <-- IMPORTANT: Replace with your link
                    elem_classes="register-button"
                )

            # Right Panel: Chat and Audio Output
            with gr.Column(scale=2):
                gr.Markdown("### المحادثة")
                # Chatbot display
                chatbot_display = gr.Chatbot(
                    [],
                    label="Chat History",
                    bubble_full_width=False,
                    avatar_images=(None, "https://i.imgur.com/1ESaD4A.png") # User, Bot placeholder
                )
                
                gr.Markdown("### استمع للرد")
                # Audio Output
                # NEW, CORRECTED CODE
                audio_output = gr.Audio(
                    label="🔊 رد الشخصية"
                )

    # --- 5. CONNECTING COMPONENTS ---
    
    # Function to clear inputs after submission
    def clear_inputs():
        return "", None

    # Submit actions for all input types
    mic_input.stop_recording(
        fn=chat_logic,
        inputs=[text_input, mic_input, character_dropdown, chat_history],
        outputs=[chatbot_display, audio_output, text_input, mic_input],
    )
    text_input.submit(
        fn=chat_logic,
        inputs=[text_input, mic_input, character_dropdown, chat_history],
        outputs=[chatbot_display, audio_output, text_input, mic_input],
    )
    submit_btn.click(
        fn=chat_logic,
        inputs=[text_input, mic_input, character_dropdown, chat_history],
        outputs=[chatbot_display, audio_output, text_input, mic_input],
    )

if __name__ == "__main__":
    print("\nStarting Saïda AI Chatbot Stand...")
    print("Make sure Ollama is running (`ollama serve`).")
    print("Make sure you have pulled a model (`ollama pull llama3`).")
    app.launch(share=False) # share=True to create a temporary public link