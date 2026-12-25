"""Tous les réglages, avec leurs valeurs par défaut, gardés dans un fichier JSON."""

import json
import os

import pendule as p

DEFAUTS = {
    # Joueurs
    "nom_0": "Joueur 1",
    "nom_1": "Camille",
    "couleur_0": "#F2B134",
    "couleur_1": "#4FC3B0",
    # Cadence
    "mode": p.FISCHER,
    "temps_0": 180,
    "temps_1": 180,
    "bonus_0": 2,
    "bonus_1": 2,
    "meme_temps": True,         # le joueur 1 a le même temps que le joueur 0
    "arret_au_drapeau": True,
    # Rythme
    "objectif_coup": 0,         # secondes visées par coup, 0 = aucun
    "tictac": "fin",            # jamais, fin, toujours
    "seuil_alerte": 20,         # secondes
    # Sons et vibrations
    "son_coup": True,
    "son_alertes": True,
    "vibration": True,
    # Écran
    "zone": "moitie",           # moitie, ecran
    "sens": "face",             # face, meme
    "dixiemes": True,
    "compteur": True,
}

CHOIX = {
    "mode": (p.SEC, p.FISCHER, p.BRONSTEIN, p.DELAI, p.SABLIER, p.PAR_COUP),
    "tictac": ("jamais", "fin", "toujours"),
    "zone": ("moitie", "ecran"),
    "sens": ("face", "meme"),
}

BORNES = {
    "temps_0": (5, 5 * 3600),
    "temps_1": (5, 5 * 3600),
    "bonus_0": (0, 120),
    "bonus_1": (0, 120),
    "objectif_coup": (0, 300),
    "seuil_alerte": (0, 120),
}

# Rouge exclu : il est réservé aux alertes.
COULEURS = ("#F2B134", "#4FC3B0", "#6FA8FF", "#B58CFF", "#F58FB8", "#9CCB4A", "#E8E4DA")

# Cadences toutes prêtes : nom, temps, bonus, mode
CADENCES = (
    ("1 min", 60, 0, p.SEC),
    ("2 + 1", 120, 1, p.FISCHER),
    ("3 + 2", 180, 2, p.FISCHER),
    ("5 min", 300, 0, p.SEC),
    ("5 + 3", 300, 3, p.FISCHER),
    ("10 + 5", 600, 5, p.FISCHER),
    ("15 + 10", 900, 10, p.FISCHER),
    ("5 s / coup", 5, 0, p.PAR_COUP),
    ("10 s / coup", 10, 0, p.PAR_COUP),
    ("30 s / coup", 30, 0, p.PAR_COUP),
    ("Sablier 1 min", 60, 0, p.SABLIER),
    ("Sablier 3 min", 180, 0, p.SABLIER),
)

MODES_AVEC_BONUS = (p.FISCHER, p.BRONSTEIN, p.DELAI)


def _valide(cle, valeur):
    """Un fichier abîmé ou ancien ne doit jamais empêcher l'app de démarrer."""
    if type(valeur) is not type(DEFAUTS[cle]):
        return False
    if cle in CHOIX:
        return valeur in CHOIX[cle]
    if cle in BORNES:
        mini, maxi = BORNES[cle]
        return mini <= valeur <= maxi
    if cle.startswith("couleur_"):
        return valeur in COULEURS
    return True


class Reglages:
    def __init__(self, fichier):
        self.fichier = fichier
        self._valeurs = dict(DEFAUTS)
        try:
            with open(fichier, encoding="utf-8") as f:
                lus = json.load(f)
        except (OSError, ValueError):
            return
        if isinstance(lus, dict):
            for cle, valeur in lus.items():
                if cle in DEFAUTS and _valide(cle, valeur):
                    self._valeurs[cle] = valeur

    def __getitem__(self, cle):
        return self._valeurs[cle]

    def __setitem__(self, cle, valeur):
        if not _valide(cle, valeur):
            raise ValueError(f"Réglage invalide : {cle} = {valeur!r}")
        self._valeurs[cle] = valeur
        self.enregistrer()

    def enregistrer(self):
        provisoire = self.fichier + ".tmp"
        with open(provisoire, "w", encoding="utf-8") as f:
            json.dump(self._valeurs, f, ensure_ascii=False, indent=2)
        os.replace(provisoire, self.fichier)

    def remettre_par_defaut(self):
        self._valeurs = dict(DEFAUTS)
        self.enregistrer()

    # --- Cadence -----------------------------------------------------------

    def choisir_cadence(self, temps, bonus, mode):
        self._valeurs.update(
            temps_0=temps, temps_1=temps, bonus_0=bonus, bonus_1=bonus,
            mode=mode, meme_temps=True,
        )
        self.enregistrer()

    def cadence(self):
        """Les arguments à donner à Pendule."""
        autre = 0 if self["meme_temps"] else 1
        avec_bonus = self["mode"] in MODES_AVEC_BONUS
        return {
            "temps": (self["temps_0"], self[f"temps_{autre}"]),
            "bonus": (self["bonus_0"], self[f"bonus_{autre}"]) if avec_bonus else (0, 0),
            "mode": self["mode"],
            "arret_au_drapeau": self["arret_au_drapeau"],
        }

    def nom_cadence(self, joueur):
        c = self.cadence()
        bonus, mode = c["bonus"][joueur], c["mode"]
        duree = p.format_duree(c["temps"][joueur])
        if mode == p.PAR_COUP:
            return f"{duree} / coup"
        if mode == p.SABLIER:
            return f"Sablier {duree}"
        return f"{duree} + {bonus} s" if bonus else duree
