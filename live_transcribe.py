import sounddevice as sd
import vosk
import queue
import json
import threading
import tkinter as tk
from tkinter import messagebox

# ======================
# CONFIG
# ======================
MODEL_PATH = "C:/Users/fabia/vosk-model-small-fr-0.22"
SAMPLE_RATE = 16000

# ======================
# GLOBALS
# ======================
q = queue.Queue()
recording = False
listening = False
rec = None
stream = None
full_text = ""

# ======================
# LOAD MODEL
# ======================
try:
    model = vosk.Model(MODEL_PATH)
except Exception as e:
    messagebox.showerror(
        "Vosk model fout",
        f"Kan het Franse model niet laden:\n{e}"
    )
    exit()

# ======================
# FIND VB-CABLE
# ======================
device_index = None
for i, d in enumerate(sd.query_devices()):
    if "CABLE" in d["name"].upper():
        device_index = i
        break

if device_index is None:
    messagebox.showerror(
        "VB-Cable niet gevonden",
        "Zet in Windows je audio-uitvoer op 'VB-Audio Cable'."
    )
    exit()

# ======================
# AUDIO CALLBACK
# ======================
def audio_callback(indata, frames, time, status):
    if recording:
        q.put(bytes(indata))

# ======================
# SPEECH RECOGNITION LOOP
# ======================
def recognition_loop():
    global full_text
    while recording:
        data = q.get()
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            text = result.get("text", "").strip()
            if text:
                full_text += text + " "
                output_box.insert(tk.END, text + " ")
                output_box.see(tk.END)

# ======================
# GUI SETUP
# ======================
root = tk.Tk()
root.title("Live Franse Audio → Tekst")
root.geometry("700x500")

# ======================
# STATUS INDICATOR
# ======================
status_label = tk.Label(
    root,
    text="● NOT LISTENING",
    bg="red",
    fg="white",
    font=("Arial", 10, "bold"),
    padx=10,
    pady=4
)
status_label.place(x=10, y=10)

def update_status():
    if listening:
        status_label.config(text="● LISTENING", bg="green")
    else:
        status_label.config(text="● NOT LISTENING", bg="red")

# ======================
# BUTTON ACTIONS
# ======================
def start_recording():
    global recording, listening, rec, stream

    if recording:
        return

    recording = True
    listening = True
    update_status()

    rec = vosk.KaldiRecognizer(model, SAMPLE_RATE)

    stream = sd.RawInputStream(
        samplerate=SAMPLE_RATE,
        blocksize=8000,
        dtype="int16",
        channels=1,
        callback=audio_callback,
        device=device_index
    )
    stream.start()

    threading.Thread(target=recognition_loop, daemon=True).start()

def stop_recording():
    global recording, listening, stream

    recording = False
    listening = False
    update_status()

    if stream:
        stream.stop()
        stream.close()
        stream = None

def reset_text():
    global full_text
    full_text = ""
    output_box.delete("1.0", tk.END)

def copy_text():
    root.clipboard_clear()
    root.clipboard_append(full_text.strip())
    root.update()

# ======================
# BUTTONS
# ======================
button_frame = tk.Frame(root)
button_frame.pack(pady=40)

tk.Button(
    button_frame,
    text="▶ Start luisteren",
    width=20,
    command=start_recording
).grid(row=0, column=0, padx=5)

tk.Button(
    button_frame,
    text="⏹ Stop luisteren",
    width=20,
    command=stop_recording
).grid(row=0, column=1, padx=5)

tk.Button(
    button_frame,
    text="♻ Reset",
    width=12,
    command=reset_text
).grid(row=0, column=2, padx=5)

tk.Button(
    button_frame,
    text="📋 Copy",
    width=12,
    command=copy_text
).grid(row=0, column=3, padx=5)

# ======================
# OUTPUT BOX
# ======================
output_box = tk.Text(root, wrap=tk.WORD, height=20)
output_box.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

# ======================
# START GUI
# ======================
root.mainloop()
