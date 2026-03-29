# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a single-file Python utility that provides a global hotkey (Alt+Q) for voice transcription using the OpenAI API (`gpt-4o-mini-transcribe` model). The application runs as a Linux system tray icon (using the `appindicator` backend for `pystray`) and allows users to record audio by pressing the hotkey. The transcribed text is copied to clipboard and pasted at the cursor position via Ctrl+V.

## Dependencies and Setup

**System Packages** (Ubuntu/Debian — required for PyGObject/appindicator):
```bash
sudo apt install libgirepository-2.0-dev gir1.2-appindicator3-0.1 libcairo2-dev pkg-config python3-dev gcc
```

**Python Requirements**: Use a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Environment Setup**: Requires `.env` file with:
```
OPENAI_API_KEY=your_openai_api_key_here
```

## Running the Application

```bash
python whisper_shortcut.py
```

The application will:
- Start a system tray icon (gray when idle)
- Listen for Alt+Q hotkey globally
- Show orange icon when recording, blue when processing
- Double-click tray icon or right-click → Quit to exit

## Architecture

**Core Components**:
- `whisper_shortcut.py`: Single-file application containing all functionality
- Global hotkey listener using `pynput`
- Audio recording with `sounddevice`
- OpenAI API transcription (`gpt-4o-mini-transcribe`)
- System tray icon with state visualization using `pystray` (appindicator backend)
- Clipboard paste using `pyperclip` and simulated Ctrl+V

**Key Functions**:
- `record_audio()`: Handles audio capture in background thread
- `transcribe_audio()`: Sends audio to OpenAI transcription API
- `copy_and_paste_text()`: Copies text to clipboard and pastes via Ctrl+V
- `on_hotkey_press()`: Main state machine for record/stop/process cycle

**State Management**:
- `recording_state`: Tracks current recording status and stream
- `audio_queue`: Thread-safe audio data collection
- Icon states: gray (idle), orange (recording), blue (processing)

## Configuration

- **Hotkey**: Alt+Q (defined in `HOTKEY` constant)
- **Audio Settings**: 44.1kHz sample rate, mono recording
- **Temp File**: `temp_recording.wav` (auto-deleted after processing)