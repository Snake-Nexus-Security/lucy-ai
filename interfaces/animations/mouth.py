import wave
import math
import time
from array import array


def audio_envelope(path):
    levels = []

    with wave.open(str(path), "rb") as audio:
        if audio.getsampwidth() != 2:
            return []

        block = max(1, int(audio.getframerate() * 0.04))

        while True:
            data = audio.readframes(block)

            if not data:
                break

            samples = array("h", data)

            rms = math.sqrt(
                sum(s * s for s in samples) /
                max(1, len(samples))
            )

            levels.append(min(1.0, rms / 2500))

    return levels


class Mouth:
    def __init__(self, face, portrait):
        self.face = face
        self.portrait = portrait
        self.frames = []
        self.levels = []
        self.started = 0

        self.calibrate(
            int(portrait.width() * 0.54),
            int(portrait.height() * 0.64)
        )

        face.bind("<Button-1>", self.select_mouth)

    def select_mouth(self, event):
        self.calibrate(event.x, event.y)

    def calibrate(self, cx, cy):
        self.frames = [self.portrait]

        rx = max(10, int(self.portrait.width() * 0.075))
        ry = max(8, int(self.portrait.height() * 0.025))

        if not (
            rx <= cx < self.portrait.width() - rx
            and ry <= cy < self.portrait.height() - ry
        ):
            return

        for strength in (0.4, 0.8, 1.2, 1.6):
            frame = self.portrait.copy()

            for y in range(cy-ry, cy+ry):
                colors = []

                for x in range(cx-rx, cx+rx):
                    dx = (x-cx)/rx
                    dy = (y-cy)/ry

                    weight = max(
                        0, (1-dx*dx)*(1-dy*dy)
                    )

                    source_y = round(
                        cy + (y-cy) /
                        (1 + strength*weight)
                    )

                    r, g, b = self.portrait.get(x, source_y)

                    colors.append(
                        f"#{r:02x}{g:02x}{b:02x}"
                    )

                frame.put(
                    "{" + " ".join(colors) + "}",
                    to=(cx-rx, y)
                )

            self.frames.append(frame)

    def start(self, levels, timestamp):
        self.levels = levels
        self.started = timestamp

    def stop(self):
        self.levels = []
        self.face.configure(image=self.portrait)

    def update(self):
        if not self.levels:
            return

        index = int((time.monotonic()-self.started)/0.04)

        if 0 <= index < len(self.levels):
            level = self.levels[index]

            frame = min(
                len(self.frames)-1,
                round(level*(len(self.frames)-1))
            )

            self.face.configure(image=self.frames[frame])
        else:
            self.stop()
