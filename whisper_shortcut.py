import os

os.environ["PYSTRAY_BACKEND"] = "appindicator"
import threading
import sounddevice as sd
import scipy.io.wavfile as wav
import openai
from pynput import keyboard
from pynput.keyboard import Controller as KeyboardController, Key
from dotenv import load_dotenv
import time
import queue
import numpy as np
from pystray import MenuItem as item, Icon
from PIL import Image, ImageDraw
import pyperclip

# --- Configuration ---
HOTKEY = {keyboard.Key.alt, keyboard.KeyCode.from_char("q")}
AUDIO_FILENAME = "temp_recording.wav"
SAMPLE_RATE = 44100

# --- Load Environment Variables ---
load_dotenv()
try:
    client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    if not client.api_key:
        raise ValueError("OPENAI_API_KEY not found.")
except ValueError as e:
    print(f"Error: {e}")
    exit()

# --- State Management ---
audio_queue = queue.Queue()
recording_state = [False, None]
keyboard_controller = KeyboardController()


# --- Icon Creation Function ---
def create_circle_image(color):
    """Creates a circular icon for the system tray."""
    width, height = 64, 64
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))  # Transparent background
    draw = ImageDraw.Draw(image)
    draw.ellipse((4, 4, width - 4, height - 4), fill=color)
    return image


def quit_action(icon=None, item=None):
    """Quits the application."""
    print("Shutting down Whisper Shortcut...")
    icon.stop()
    os._exit(0)


def toggle_recording(icon, item):
    """Menu action to start/stop recording."""
    on_hotkey_press()


def get_record_label(item):
    """Dynamic label for the recording menu item."""
    return "Stop Recording" if recording_state[0] else "Start Recording"


# --- Create icons for all three states ---
icon_idle = create_circle_image("gray")
icon_recording = create_circle_image("#ff8c00")  # A nice orange color
icon_processing = create_circle_image(
    "dodgerblue"
)  # <<< NEW: A blue color for processing


# --- Core Functions (unchanged) ---
def record_audio():
    # Update icon to "recording"
    icon.icon = icon_recording
    print("Starting recording...")

    def callback(indata, frames, time, status):
        audio_queue.put(indata.copy())

    stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=callback)
    recording_state[1] = stream
    stream.start()
    print("Recording... Press Alt+Q again to stop.")


def stop_and_save_audio():
    if recording_state[1] and isinstance(recording_state[1], sd.InputStream):
        print("Stopping recording...")
        recording_state[1].stop()
        recording_state[1].close()
        recorded_chunks = []
        while not audio_queue.empty():
            recorded_chunks.append(audio_queue.get())
        if not recorded_chunks:
            return False
        full_recording = np.concatenate(recorded_chunks, axis=0)
        wav.write(AUDIO_FILENAME, SAMPLE_RATE, full_recording)
        print(f"Audio saved to {AUDIO_FILENAME}")
        return True
    return False


def transcribe_audio(filepath):
    print("Transcribing audio...")
    try:
        with open(filepath, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model="gpt-4o-mini-transcribe", file=audio_file
            )
        print("Transcription successful.")
        return transcription.text
    except Exception as e:
        print(f"An error occurred during transcription: {e}")
        return None


def copy_and_paste_text(text):
    """
    Copies text to clipboard and attempts to paste it at the current cursor position.
    Falls back to clipboard-only if pasting fails.
    """
    print(f"Processing text: {text}")

    # Always copy to clipboard first as a fallback
    pyperclip.copy(text)
    print("Text copied to clipboard!")

    # Attempt to paste automatically
    try:
        print("Attempting to paste at cursor position...")
        time.sleep(0.1)  # Small delay to ensure clipboard is ready

        # Use Ctrl+V to paste
        keyboard_controller.press(Key.ctrl)
        keyboard_controller.press(keyboard.KeyCode.from_char("v"))
        keyboard_controller.release(keyboard.KeyCode.from_char("v"))
        keyboard_controller.release(Key.ctrl)

        print("✓ Text pasted successfully at cursor position!")
        return True

    except Exception as e:
        print(
            f"⚠ Auto-paste failed ({e}), but text is available in clipboard for manual paste (Ctrl+V)"
        )
        return False


# --- Hotkey Handler (with new processing state) ---
def on_hotkey_press():
    if not recording_state[0]:
        recording_state[0] = True
        threading.Thread(target=record_audio, daemon=True).start()
    else:
        # --- Stop Recording and Process ---
        if stop_and_save_audio():
            # <<< NEW: Change icon to "processing" blue
            icon.icon = icon_processing
            print("Processing... (transcribing and attempting to paste)")

            transcribed_text = transcribe_audio(AUDIO_FILENAME)
            if transcribed_text:
                copy_and_paste_text(transcribed_text)

            if os.path.exists(AUDIO_FILENAME):
                os.remove(AUDIO_FILENAME)

            # Reset state for the next run
            recording_state[0] = False
            recording_state[1] = None
            with audio_queue.mutex:
                audio_queue.queue.clear()

            # Change icon back to "idle" grey after clipboard is ready
            icon.icon = icon_idle
            print("\nReady. Press Alt+Q to start a new recording.")


# --- Main Application Setup ---
def setup_hotkey_listener():
    current_keys = set()

    def on_press(key):
        if key in HOTKEY:
            current_keys.add(key)
            if all(k in current_keys for k in HOTKEY):
                on_hotkey_press()

    def on_release(key):
        try:
            current_keys.remove(key)
        except KeyError:
            pass

    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()


# Create the tray icon, starting with the idle icon
icon = Icon(
    "WhisperShortcut",
    icon=icon_idle,
    title="Whisper Shortcut - Click or Alt+Q to record",
    menu=(
        item(get_record_label, toggle_recording, default=True),
        item("Quit", quit_action),
    ),
)

if __name__ == "__main__":
    print("Starting Whisper Shortcut utility...")
    listener_thread = threading.Thread(target=setup_hotkey_listener, daemon=True)
    listener_thread.start()

    print("Tray icon is running. Right-click to quit.")
    icon.run()
