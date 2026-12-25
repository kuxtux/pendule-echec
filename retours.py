"""Les sons et les vibrations."""

import os

from kivy.core.audio import SoundLoader
from kivy.logger import Logger
from kivy.utils import platform

NOMS = ("coup_0", "coup_1", "tic", "tac", "depasse", "alerte", "drapeau")


class Retours:
    def __init__(self, dossier):
        self._sons = {
            nom: SoundLoader.load(os.path.join(dossier, nom + ".wav")) for nom in NOMS
        }
        self._vibreur = self._effet = None
        if platform == "android":
            self._preparer_vibreur()

    def _preparer_vibreur(self):
        from jnius import autoclass, cast

        activite = autoclass("org.kivy.android.PythonActivity").mActivity
        vibreur = cast("android.os.Vibrator", activite.getSystemService("vibrator"))
        if vibreur.hasVibrator():
            self._vibreur = vibreur
            self._effet = autoclass("android.os.VibrationEffect")

    def son(self, nom):
        son = self._sons[nom]
        if son:
            son.stop()
            son.play()

    def vibrer(self, millisecondes):
        if self._vibreur is None:
            return
        try:
            self._vibreur.vibrate(self._effet.createOneShot(millisecondes, -1))
        except Exception as erreur:  # une vibration ratée n'arrête pas la partie
            Logger.warning(f"Pendule: vibration impossible ({erreur})")
