import time
from pathlib import Path

import pygame

SOUND_PATH = Path(__file__).resolve().parent / "sounds" / "alarm01.mp3"

pygame.mixer.init()

pygame.mixer.music.load(str(SOUND_PATH))

pygame.mixer.music.play(loops=4)

print("再生開始")

while pygame.mixer.music.get_busy():
    time.sleep(0.1)

print("再生終了")

pygame.mixer.quit()