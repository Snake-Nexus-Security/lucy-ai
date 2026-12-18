import tkinter as tk
import sys
import shutil
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE))

from learning.statistics import statistics

BG = "#050805"
GREEN = "#76FF03"
MUTED = "#829582"
PANEL = "#101910"

root = tk.Tk()
root.title("Lucy AI | Snake Nexus Security")
root.geometry("850x650")
root.configure(bg=BG)
root.minsize(700, 600)

def label(parent, text, size=12, color=GREEN):
    return tk.Label(
        parent,
        text=text,
        font=("DejaVu Sans Mono", size),
        fg=color,
        bg=parent["bg"]
    )

label(root, "SNAKE NEXUS SECURITY", 20).pack(pady=15)
label(root, "LUCY // VISUAL INTELLIGENCE", 12).pack()

body = tk.Frame(root, bg=BG)
body.pack(fill="both", expand=True, padx=25, pady=15)

left = tk.Frame(body, bg=BG)
left.pack(side="left", expand=True, fill="both")

original = tk.PhotoImage(
    file=str(BASE / "interfaces/assets/lucy.png")
)

portrait = original.subsample(3, 3)

face = tk.Label(
    left,
    image=portrait,
    bg=BG,
    borderwidth=0
)
face.pack()

right = tk.Frame(body, bg=PANEL, padx=20, pady=20)
right.pack(side="right", fill="both")

label(right, "SYSTEM TELEMETRY", 15).pack(pady=10)

clock = label(right, "", 16)
clock.pack(pady=10)

ram = label(right, "", 11)
ram.pack(pady=5)

storage = label(right, "", 11)
storage.pack(pady=5)

label(right, "ACADEMY INTELLIGENCE", 15).pack(pady=25)

academy = label(right, "", 11)
academy.configure(justify="left", anchor="w")
academy.pack(fill="x")

status = label(right, "ONLINE", 16)
status.pack(pady=25)

pulse = tk.Canvas(
    right,
    width=260,
    height=50,
    bg=PANEL,
    highlightthickness=0
)
pulse.pack()

def telemetry():
    clock.config(
        text=datetime.now().strftime("%H:%M:%S")
    )

    mem = {}

    with open("/proc/meminfo") as f:
        for line in f:
            key, value = line.split(":", 1)
            mem[key] = int(value.split()[0])

    total = mem["MemTotal"] / 1048576
    available = mem["MemAvailable"] / 1048576

    ram.config(
        text=f"RAM: {total-available:.1f}/{total:.1f} GiB"
    )

    disk = shutil.disk_usage("/")

    storage.config(
        text=f"ROOT FREE: {disk.free/1024**3:.0f} GiB"
    )

    root.after(1000, telemetry)

def refresh_academy():
    try:
        s = statistics()

        academy.config(text=(
            f"Indexed subjects: {s['indexed_subjects']}\n\n"
            f"Technical sections: {s['technical_sections']}\n\n"
            f"Pending subjects: {s['pending_subjects']}\n\n"
            f"Verified records: {s['verified_records']}\n\n"
            f"Exam passes: {s['recognition_passes']}\n\n"
            f"Revision required: {s['revision_required']}"
        ))
    except Exception:
        academy.config(text="Academy data unavailable")

    root.after(15000, refresh_academy)

def animate(step=0):
    import math

    pulse.delete("all")

    for i in range(30):
        height = 4 + abs(
            math.sin(i * 0.6 + step * 0.2)
        ) * 30

        x = i * 8 + 10

        pulse.create_rectangle(
            x, 25-height/2,
            x+4, 25+height/2,
            fill=GREEN,
            outline=""
        )

    root.after(80, animate, step+1)


import threading
import queue
import time

from core.voice import speak
from interfaces.animations.mouth import Mouth, audio_envelope

mouth = Mouth(face, portrait)

requests = queue.Queue()
events = queue.Queue()

chat = tk.Text(
    left,
    height=5,
    bg="#101910",
    fg="#76FF03",
    insertbackground="#76FF03",
    font=("DejaVu Sans", 10),
    wrap="word"
)
chat.pack(fill="both", expand=True, padx=5, pady=3)

controls = tk.Frame(root, bg=BG)
controls.pack(side="bottom", fill="x", padx=15, pady=10, before=body)

entry = tk.Entry(
    controls,
    bg="#101910",
    fg="white",
    insertbackground="white",
    font=("DejaVu Sans", 11)
)
entry.pack(side="left", fill="x", expand=True)


def append_chat(text):
    chat.insert("end", text + "\\n\\n")
    chat.see("end")


def submit(event=None):
    question = entry.get().strip()

    if not question:
        return

    entry.delete(0, "end")
    append_chat("YOU: " + question)

    entry.configure(state="disabled")
    send.configure(state="disabled")
    status.configure(text="THINKING")

    requests.put(question)


def conversation_worker():
    # Import the brain in this worker so its SQLite
    # connection belongs to the correct thread.
    from brain import think

    while True:
        question = requests.get()

        try:
            started = time.monotonic()

            answer = think(question)

            elapsed = time.monotonic() - started

            events.put(("answer", answer))
            events.put(("timing", elapsed))
            events.put(("state", "PREPARING VOICE"))

            def playback(audio):
                levels = audio_envelope(audio)
                events.put((
                    "speaking",
                    (levels, time.monotonic())
                ))

            speak(answer, on_play=playback)

            events.put(("done", None))

        except Exception as error:
            events.put(("error", str(error)))


send = tk.Button(
    controls,
    text="SEND",
    command=submit,
    bg="#76FF03",
    fg="#050805"
)
send.pack(side="right", padx=5)

entry.bind("<Return>", submit)


def process_events():
    while True:
        try:
            kind, value = events.get_nowait()
        except queue.Empty:
            break

        if kind == "answer":
            append_chat("LUCY: " + value)

        elif kind == "timing":
            append_chat(f"Response time: {value:.1f}s")

        elif kind == "state":
            status.configure(text=value)

        elif kind == "speaking":
            status.configure(text="SPEAKING")
            mouth.start(*value)

        elif kind in ("done", "error"):
            mouth.stop()

            status.configure(
                text="STANDBY" if kind == "done" else "ERROR"
            )

            if kind == "error":
                append_chat("SYSTEM ERROR: " + value)

            entry.configure(state="normal")
            send.configure(state="normal")
            entry.focus_set()

    mouth.update()
    root.after(40, process_events)


threading.Thread(
    target=conversation_worker,
    daemon=True
).start()

process_events()
status.configure(text="STANDBY")


telemetry()
refresh_academy()
animate()

root.mainloop()
