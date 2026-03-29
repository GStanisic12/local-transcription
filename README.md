# Whisper Shortcut

A lightweight Linux utility that provides global voice-to-text transcription via a hotkey. Press **Alt+Q** to start recording, press again to stop — the transcribed text is automatically pasted at your cursor position.

Uses the OpenAI API (`gpt-4o-mini-transcribe` model) for transcription.

## Prerequisites

**System packages** (Ubuntu/Debian):

```bash
sudo apt install libgirepository-2.0-dev gir1.2-appindicator3-0.1 libcairo2-dev pkg-config python3-dev gcc
```

**OpenAI API key**: Create a `.env` file in the project root:

```
OPENAI_API_KEY=your_key_here
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
source .venv/bin/activate
python whisper_shortcut.py
```

A system tray icon indicates the current state:
- **Gray** — idle, ready to record
- **Orange** — recording in progress
- **Blue** — processing (transcribing and pasting)

### Hotkey

- **Alt+Q** — toggle recording on/off

When recording stops, the audio is sent to the OpenAI API for transcription. The result is copied to your clipboard and automatically pasted at the current cursor position via Ctrl+V.

### Desktop Launcher

To run Whisper Shortcut as an app you can search for and launch from your desktop environment (tested on Cinnamon/MATE/XFCE):

1. Copy the included template:
   ```bash
   cp whisper-shortcut.desktop.example whisper-shortcut.desktop
   ```

2. Edit `whisper-shortcut.desktop` and replace both `/CHANGE/THIS/PATH/` entries with the actual path to this project (e.g. `/home/youruser/code/local-transcription`).

3. Install it to your applications menu:
   ```bash
   cp whisper-shortcut.desktop ~/.local/share/applications/
   ```

The app should now appear when you search "Whisper Shortcut" in your application menu. It will launch in the background and place an icon in your system tray.

## How It Works

1. Global hotkey listener (`pynput`) captures Alt+Q presses
2. Audio is recorded via `sounddevice` and saved as a temporary WAV file
3. The WAV file is sent to the OpenAI transcription API
4. Transcribed text is copied to clipboard (`pyperclip`) and pasted via simulated Ctrl+V
5. Temporary audio file is cleaned up
