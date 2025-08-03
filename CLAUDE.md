# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a single-file Python utility that provides a global hotkey (Alt+Q) for voice transcription using OpenAI's Whisper API. The application runs as a system tray icon and allows users to record audio by pressing the hotkey and automatically transcribes and types the result.

## Dependencies and Setup

**Python Requirements**: Install dependencies using:
```bash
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
- OpenAI Whisper API integration for transcription
- System tray icon with state visualization using `pystray`

**Key Functions**:
- `record_audio()`: Handles audio capture in background thread
- `transcribe_audio()`: Sends audio to OpenAI Whisper API
- `type_text()`: Types transcribed text using keyboard controller
- `on_hotkey_press()`: Main state machine for record/stop/process cycle

**State Management**:
- `recording_state`: Tracks current recording status and stream
- `audio_queue`: Thread-safe audio data collection
- Icon states: gray (idle), orange (recording), blue (processing)

## Configuration

- **Hotkey**: Alt+Q (defined in `HOTKEY` constant)
- **Audio Settings**: 44.1kHz sample rate, mono recording
- **Temp File**: `temp_recording.wav` (auto-deleted after processing)