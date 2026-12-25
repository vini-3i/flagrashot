import math
import random
import struct
import wave
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "flagra" / "assets" / "sounds"
RATE = 22050


def tone(frequency, seconds, volume=0.35):
    total = int(RATE * seconds)
    return [volume * math.sin(2 * math.pi * frequency * i / RATE) * min(1, i / 120) * (1 - i / total) ** 2
            for i in range(total)]


def click(seconds, volume, generator):
    total = int(RATE * seconds)
    return [volume * generator.uniform(-1, 1) * (1 - i / total) ** 3 for i in range(total)]


def silence(seconds):
    return [0.0] * int(RATE * seconds)


def main():
    generator = random.Random(7)
    sounds = {
        "obturador": click(0.045, 0.5, generator) + silence(0.05) + click(0.07, 0.35, generator),
        "toque": tone(880, 0.22),
        "duplo": tone(660, 0.12) + silence(0.02) + tone(990, 0.2),
    }
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, samples in sounds.items():
        with wave.open(str(FOLDER / f"{name}.wav"), "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes(b"".join(struct.pack("<h", int(value * 32767)) for value in samples))


if __name__ == "__main__":
    main()
