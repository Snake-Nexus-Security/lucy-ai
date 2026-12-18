import subprocess
import tempfile
import fcntl
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
KOKORO = BASE / "voice/kokoro"


def speak(text, on_play=None, display=True):
    if display:
        print(f"LUCY: {text}", flush=True)

    spoken = re.sub(
        r"```[\s\S]*?```",
        "The code example is displayed on your screen.",
        text
    )

    spoken = re.sub(r"[*`#]", "", spoken)

    if not spoken.strip():
        return

    with tempfile.TemporaryDirectory() as folder:
        audio = Path(folder) / "speech.wav"

        try:
            subprocess.run(
                [
                    str(KOKORO / ".venv/bin/python"),
                    str(KOKORO / "synthesize.py"),
                    str(audio)
                ],
                input=spoken,
                text=True,
                check=True,
                timeout=300
            )

        except Exception as error:
            print("[ISABELLA ERROR]", error)
            print("[VOICE] Falling back to Jenny")

            subprocess.run([
                str(BASE / ".venv/bin/python"),
                "-m", "piper_tts",
                "--data-dir", str(BASE / "voice"),
                "-m", "en_GB-jenny_dioco-medium",
                "-f", str(audio),
                "--", spoken
            ], check=True, timeout=300)

        with (BASE / "cache/speech.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)

            player = subprocess.Popen(
                ["aplay", "-q", str(audio)]
            )

            try:
                if on_play:
                    on_play(audio)

                if player.wait() != 0:
                    raise RuntimeError("Audio playback failed")

            finally:
                if player.poll() is None:
                    player.terminate()
                    player.wait()
