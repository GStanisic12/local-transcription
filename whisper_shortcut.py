import os
import threading
import sounddevice as sd
import scipy.io.wavfile as wav
import openai
from pynput import keyboard
from pynput.keyboard import Controller as KeyboardController
from dotenv import load_dotenv
import time
import queue
import numpy as np
from pystray import MenuItem as item, Icon
from PIL import Image, ImageDraw

# --- Configuration ---
HOTKEY = {keyboard.Key.alt, keyboard.KeyCode.from_char('q')}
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
    image = Image.new('RGBA', (width, height), (0, 0, 0, 0)) # Transparent background
    draw = ImageDraw.Draw(image)
    draw.ellipse((4, 4, width - 4, height - 4), fill=color)
    return image

def quit_action(icon=None, item=None):
    """Quits the application."""
    print("Shutting down Whisper Shortcut...")
    icon.stop()
    os._exit(0)

def on_icon_activated(icon):
    """Called when the icon is double-clicked."""
    quit_action(icon)

# --- Create icons for all three states ---
icon_idle = create_circle_image('gray')
icon_recording = create_circle_image('#ff8c00')  # A nice orange color
icon_processing = create_circle_image('dodgerblue') # <<< NEW: A blue color for processing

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
        if not recorded_chunks: return False
        full_recording = np.concatenate(recorded_chunks, axis=0)
        wav.write(AUDIO_FILENAME, SAMPLE_RATE, full_recording)
        print(f"Audio saved to {AUDIO_FILENAME}")
        return True
    return False

def transcribe_audio(filepath):
    print("Transcribing audio...")
    try:
        with open(filepath, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(model="whisper-1", file=audio_file)
        print("Transcription successful.")
        return transcription.text
    except Exception as e:
        print(f"An error occurred during transcription: {e}")
        return None

def type_text(text):
    print(f"Typing out: {text}")
    time.sleep(0.1)
    keyboard_controller.type(text)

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
            print("Processing... (transcribing and typing)")

            transcribed_text = transcribe_audio(AUDIO_FILENAME)
            if transcribed_text:
                type_text(transcribed_text)
            
            if os.path.exists(AUDIO_FILENAME):
                os.remove(AUDIO_FILENAME)
        
        # Reset state for the next run
        recording_state[0] = False
        recording_state[1] = None
        with audio_queue.mutex:
            audio_queue.queue.clear()
        
        # <<< UPDATED: Change icon back to "idle" grey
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
        except KeyError: pass
    
    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()

def quit_action(icon, item):
    icon.stop()
    os._exit(0)

# Create the tray icon, starting with the idle icon
icon = Icon(
    'WhisperShortcut',
    icon=icon_idle,
    title='Whisper Shortcut (Alt+Q) - Double-click to quit',
    menu=(item('Quit', quit_action),),
    on_activated=on_icon_activated  # <<< NEW: Double-click handler
)

if __name__ == "__main__":
    print("Starting Whisper Shortcut utility...")
    listener_thread = threading.Thread(target=setup_hotkey_listener, daemon=True)
    listener_thread.start()
    
    print("Tray icon is running. Right-click to quit.")
    icon.run()