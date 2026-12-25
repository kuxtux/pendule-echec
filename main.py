"""Pendule d'échecs pour smartphone posé à plat à côté de l'échiquier."""

import os

from kivy.config import Config
from kivy.utils import platform

if platform != "android":  # sur ordinateur, une fenêtre en forme de téléphone
    Config.set("graphics", "width", "400")
    Config.set("graphics", "height", "800")
    Config.set("input", "mouse", "mouse,disable_multitouch")

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.screenmanager import NoTransition, ScreenManager

import pendule as p
from composants import FOND
from ecran_jeu import EcranJeu
from ecran_reglages import EcranReglages
from reglages import Reglages
from retours import Retours

DOSSIER = os.path.dirname(os.path.abspath(__file__))
TOUCHE_RETOUR = 27


class PenduleApp(App):
    title = "Pendule d’échecs"
    icon = os.path.join(DOSSIER, "images", "icone.png")

    def build(self):
        Window.clearcolor = FOND
        Window.allow_screensaver = False  # l'écran reste allumé
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self._clavier)

        self.reglages = Reglages(os.path.join(self.user_data_dir, "reglages.json"))
        retours = Retours(os.path.join(DOSSIER, "sons"))
        self.jeu = EcranJeu(self.reglages, retours, self.ouvrir_reglages, name="jeu")
        self.page_reglages = EcranReglages(
            self.reglages, self.fermer_reglages, name="reglages")
        self.ecrans = ScreenManager(transition=NoTransition())
        self.ecrans.add_widget(self.jeu)
        self.ecrans.add_widget(self.page_reglages)
        return self.ecrans

    def ouvrir_reglages(self):
        self.page_reglages.partie_en_cours = self.jeu.pendule.etat == p.PAUSE
        self.ecrans.current = "reglages"

    def fermer_reglages(self):
        self.jeu.appliquer_reglages()
        self.ecrans.current = "jeu"

    def on_pause(self):
        """Un appel, une autre application : la partie se met en pause."""
        self.jeu.pause()
        return True

    def _clavier(self, _, touche, *__):
        if touche != TOUCHE_RETOUR:
            return False
        if self.ecrans.current == "reglages":
            self.fermer_reglages()
        elif self.jeu.pendule.etat == p.EN_COURS:
            self.jeu.pause()
        elif platform == "android":  # quitter sans perdre la partie
            from jnius import autoclass

            autoclass("org.kivy.android.PythonActivity").mActivity.moveTaskToBack(True)
        else:
            return False
        return True


if __name__ == "__main__":
    PenduleApp().run()
