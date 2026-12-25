"""Fabrique les fichiers de sons/ (à relancer seulement pour changer les sons).

    .venv/bin/python outils/generer_sons.py
"""

import math
import random
import struct
import wave
from pathlib import Path

FREQUENCE = 44100
DOSSIER = Path(__file__).resolve().parent.parent / "sons"


def frappe(hauteur, duree, volume, bruit=0.0):
    """Un choc sec : une note qui s'éteint très vite, avec un peu de bruit."""
    hasard = random.Random(1)
    n = int(duree * FREQUENCE)
    son = []
    for i in range(n):
        t = i / FREQUENCE
        extinction = math.exp(-t * 7 / duree)
        note = math.sin(2 * math.pi * hauteur * t)
        note += 0.5 * math.sin(2 * math.pi * hauteur * 2.4 * t) * math.exp(-t * 200)
        souffle = hasard.uniform(-1, 1) * bruit * math.exp(-t * 500)
        son.append(volume * (note * 0.6 + souffle) * extinction)
    return son


def bip(hauteur, duree, volume):
    n = int(duree * FREQUENCE)
    bord = 0.008 * FREQUENCE
    return [
        volume * min(1, i / bord, (n - i) / bord)
        * math.sin(2 * math.pi * hauteur * i / FREQUENCE)
        for i in range(n)
    ]


def silence(duree):
    return [0.0] * int(duree * FREQUENCE)


def ecrire(nom, son):
    with wave.open(str(DOSSIER / f"{nom}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(FREQUENCE)
        f.writeframes(b"".join(
            struct.pack("<h", int(32767 * max(-1.0, min(1.0, x)))) for x in son
        ))


DOSSIER.mkdir(exist_ok=True)
ecrire("coup_0", frappe(620, 0.09, 1.0, bruit=0.6))
ecrire("coup_1", frappe(820, 0.09, 1.0, bruit=0.6))
ecrire("tic", frappe(2300, 0.03, 0.6))
ecrire("tac", frappe(1700, 0.03, 0.6))
ecrire("depasse", bip(440, 0.14, 0.6))
ecrire("alerte", bip(880, 0.09, 0.7) + silence(0.05) + bip(1175, 0.12, 0.7))
ecrire("drapeau", bip(784, 0.18, 0.8) + bip(587, 0.18, 0.8) + bip(392, 0.5, 0.8))
