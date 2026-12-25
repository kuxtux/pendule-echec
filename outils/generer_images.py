"""Fabrique l'icône et l'écran d'accueil dans images/.

    .venv/bin/python outils/generer_images.py
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw

FOND, AMBRE, TURQUOISE = "#14161A", "#F2B134", "#4FC3B0"
DOSSIER = Path(__file__).resolve().parent.parent / "images"
TAILLE, FINESSE = 432, 4  # dessin agrandi 4 fois puis réduit, pour lisser les bords


def cadran(rayon, fond=None):
    """Un cadran coupé en deux, une couleur par joueur."""
    n = TAILLE * FINESSE
    image = Image.new("RGBA", (n, n), fond or (0, 0, 0, 0))
    dessin = ImageDraw.Draw(image)
    c, r = n / 2, rayon * FINESSE
    boite = (c - r, c - r, c + r, c + r)
    dessin.pieslice(boite, 180, 360, fill=TURQUOISE)
    dessin.pieslice(boite, 0, 180, fill=AMBRE)
    dessin.rectangle((c - r, c - r * 0.05, c + r, c + r * 0.05), fill=FOND)
    angle = math.radians(35)
    pointe = (c + r * 0.72 * math.sin(angle), c - r * 0.72 * math.cos(angle))
    largeur = int(r * 0.13)
    dessin.line(((c, c), pointe), fill=FOND, width=largeur)
    for x, y, rond in ((*pointe, largeur / 2), (c, c, r * 0.15)):
        dessin.ellipse((x - rond, y - rond, x + rond, y + rond), fill=FOND)
    return image.resize((TAILLE, TAILLE), Image.LANCZOS)


DOSSIER.mkdir(exist_ok=True)
cadran(180, FOND).save(DOSSIER / "icone.png")
cadran(120).save(DOSSIER / "icone_avant.png")
Image.new("RGBA", (TAILLE, TAILLE), FOND).save(DOSSIER / "icone_fond.png")
cadran(110, FOND).save(DOSSIER / "accueil.png")
