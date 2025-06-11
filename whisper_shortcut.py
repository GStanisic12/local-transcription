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

# --- Configuration ---
HOTKEY = {keyboard.Key.alt, keyboard.KeyCode.from_char("q")}
AUDIO_FILENAME = "temp_recording.wav"
SAMPLE_RATE = 44100  # Standard sample rate for audio

# --- Load Environment Variables ---
load_dotenv()
try:
    # This is the new way to initialize the OpenAI client since v1.0.0
    client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    if not client.api_key:
        raise ValueError("OPENAI_API_KEY not found in .env file or environment.")
except ValueError as e:
    print(f"Error: {e}")
    print("Please make sure you have a .env file with your OPENAI_API_KEY.")
    exit()

# --- State Management ---
# We use a thread-safe queue to pass audio data from the callback to the main thread
audio_queue = queue.Queue()
# State tracks if we are currently recording and holds the stream object
recording_state = [False, None]  # [is_recording, stream_object]
keyboard_controller = KeyboardController()

# --- Core Functions ---


def record_audio():
    """Records audio from the microphone using a callback to populate a queue."""
    print("Starting recording...")

    # This function is called by sounddevice for each new audio chunk
    def callback(indata, frames, time, status):
        if status:
            print(status)
        audio_queue.put(indata.copy())

    # Start recording in a non-blocking stream
    stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=callback)
    recording_state[1] = stream  # Store the stream object to be able to stop it
    stream.start()

    print("Recording... Press Alt+Q again to stop.")


def stop_and_save_audio():
    """Stops the recording stream and saves the audio from the queue to a WAV file."""
    if recording_state[1] and isinstance(recording_state[1], sd.InputStream):
        print("Stopping recording...")
        recording_state[1].stop()
        recording_state[1].close()

        # Retrieve all audio chunks from the queue
        recorded_chunks = []
        while not audio_queue.empty():
            recorded_chunks.append(audio_queue.get())

        if not recorded_chunks:
            print("Warning: No audio data was recorded.")
            return False

        # Combine chunks into a single NumPy array
        full_recording = np.concatenate(recorded_chunks, axis=0)

        # Save the recording to a WAV file
        wav.write(AUDIO_FILENAME, SAMPLE_RATE, full_recording)
        print(f"Audio saved to {AUDIO_FILENAME}")
        return True
    return False


def transcribe_audio(filepath):
    """Sends audio to OpenAI Whisper API and returns the text."""
    print("Transcribing audio...")
    try:
        with open(filepath, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model="whisper-1", file=audio_file
            )
        print("Transcription successful.")
        return transcription.text
    except Exception as e:
        print(f"An error occurred during transcription: {e}")
        return None


def type_text(text):
    """Simulates typing the given text into the active window."""
    print(f"Typing out: {text}")
    time.sleep(0.1)  # Small delay to allow you to switch focus if needed
    keyboard_controller.type(text)


# --- Hotkey Handler ---


def on_hotkey_press():
    """The main function to be called when the hotkey is pressed."""
    if not recording_state[0]:
        # --- Start Recording ---
        recording_state[0] = True
        # Run recording in a separate thread to not block the listener
        threading.Thread(target=record_audio).start()
    else:
        # --- Stop Recording and Process ---
        if stop_and_save_audio():
            transcribed_text = transcribe_audio(AUDIO_FILENAME)
            if transcribed_text:
                type_text(transcribed_text)

            # Clean up the temporary audio file
            if os.path.exists(AUDIO_FILENAME):
                os.remove(AUDIO_FILENAME)

        # Reset state for the next run
        recording_state[0] = False
        recording_state[1] = None
        # Ensure the queue is empty for the next recording
        with audio_queue.mutex:
            audio_queue.queue.clear()
        print("\nReady. Press Alt+Q to start a new recording.")


def main():
    """Sets up and runs the global hotkey listener."""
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

    print("Wispr-like script is running...")
    print("Press Alt+Q to start/stop recording.")

    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()


if __name__ == "__main__":
    main()
