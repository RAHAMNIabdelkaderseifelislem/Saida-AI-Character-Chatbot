# 🇩🇿 Saïda AI Character Chatbot Stand

This project is an interactive, locally-running AI chatbot created for an event in Saïda, Algeria, to promote a 2-week programming course. It features five distinct characters with whom users can interact using voice or text.

The application uses:
- **UI**: Gradio
- **Voice Input (STT)**: Vosk
- **Voice Output (TTS)**: Coqui TTS
- **Language Model (LLM)**: Ollama (running locally)

## System Prerequisites
- **OS**: Windows 11
- **Command Line**: PowerShell
- **Python**: 3.10+
- **Ollama**: Installed and running. [Download here](https://ollama.com/).
- **Hardware**: A capable PC with an NVIDIA GPU (for faster TTS) is recommended.

## ⚙️ Setup Instructions

Follow these steps in PowerShell to get the project running.

### 1. Clone the Project
If you received this as a folder, you can skip this step. Otherwise, clone the repository:
```powershell
git clone <your-repo-url>
cd saida-ai-stand
```

### 2. Create and Activate a Virtual Environment
This isolates the project's dependencies from your system's Python.
```powershell
# Create the virtual environment
python -m venv venv

# Activate it (you must do this every time you open a new terminal)
.\venv\Scripts\Activate.ps1
```
You will know it's active when you see `(venv)` at the beginning of your PowerShell prompt.

### 3. Install Dependencies
Install all the required Python packages from the `requirements.txt` file.
```powershell
pip install -r requirements.txt
```

### 4. Download AI Models (Offline Preparation)

**This is a critical step to ensure the app runs offline at the event.**

#### a) Ollama LLM Model
You need a model for Ollama to use. We recommend `llama3`.
```powershell
# Pull the llama3 model (requires internet)
ollama pull llama3
```

#### b) Vosk Speech-to-Text Model (Arabic)
The application is configured to use the small Arabic model.
1.  **Download the model:** [vosk-model-small-ar-0.22.zip](https://alphacephei.com/vosk/models/vosk-model-small-ar-0.22.zip)
2.  **Unzip the file.**
3.  **Place the resulting folder** (which should be named `vosk-model-small-ar-0.22`) directly inside your main `saida-ai-stand/` project folder.

#### c) Coqui Text-to-Speech Models
The first time you run the `app.py` script, it will automatically download the required Arabic and English TTS models. **You must run the app at least once with an internet connection to cache these models.** After that, they will be available offline.

## ▶️ Running the Application

1.  **Start Ollama**: Open a new PowerShell terminal and run the following command. Keep this terminal open.
    ```powershell
    ollama serve
    ```
2.  **Activate Environment**: In your original PowerShell terminal where you set up the project, ensure your virtual environment is active.
    ```powershell
    .\venv\Scripts\Activate.ps1
    ```
3.  **Run the Python App**:
    ```powershell
    python app.py
    ```
4.  **Access the UI**: The terminal will output a local URL, usually `http://127.0.0.1:7860`. Open this URL in your web browser to use the chatbot stand.

## 📁 File Structure

```tree
saida-ai-stand/
├── venv/                   # Python virtual environment (created by you)
├── vosk-model-small-ar-0.22/ # Vosk model folder (downloaded by you)
├── app.py                  # Main Gradio application script
├── requirements.txt        # Python package dependencies
├── README.md               # This setup guide
├── audio/                  # Stores generated character voice .wav files
└── characters/             # Contains the personality prompts for the AI
    ├── cheikh_bouamama.txt
    ├── fatma_moudjahida.txt
    ├── zaki_the_coder.txt
    ├── emma_intern.txt
    └── sensei_bot.txt
```