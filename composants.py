"""Couleurs et petits éléments d'interface communs aux deux écrans."""

import math

from kivy.clock import Clock
from kivy.graphics import (
    Color, Line, SmoothEllipse, SmoothLine, SmoothRoundedRectangle, SmoothTriangle,
)
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex

FOND = get_color_from_hex("#14161A")
PANNEAU = get_color_from_hex("#1F2229")
TOUCHE = get_color_from_hex("#2E323C")
TEXTE = get_color_from_hex("#ECEAE4")
DISCRET = get_color_from_hex("#9AA0AC")
SOMBRE = get_color_from_hex("#14161A")
ROUGE = get_color_from_hex("#E5483F")
ACCENT = get_color_from_hex("#F2B134")


def melange(a, b, part):
    """Mélange deux couleurs : part=0 donne a, part=1 donne b."""
    return [x + (y - x) * part for x, y in zip(a, b)]


class Texte(Label):
    """Un texte aligné à gauche, qui passe à la ligne et ajuste sa hauteur."""

    def __init__(self, text, taille=16, couleur=TEXTE, **options):
        super().__init__(
            text=text, font_size=sp(taille), color=couleur, halign="left",
            valign="middle", size_hint_y=None, **options,
        )
        self.bind(width=self._largeur, texture_size=self._hauteur)

    def _largeur(self, _, largeur):
        self.text_size = (largeur, None)

    def _hauteur(self, _, taille):
        self.height = taille[1]


class Icone(ButtonBehavior, Widget):
    """Un bouton rond dessiné, avec une légende dessous."""

    couleur = ListProperty(TEXTE)

    def __init__(self, dessin, legende="", action=None, **options):
        super().__init__(**options)
        self._dessin = getattr(self, "_" + dessin)
        self._legende = Label(text=legende, font_size=sp(11), color=DISCRET)
        self.add_widget(self._legende)
        self.bind(pos=self._tracer, size=self._tracer, state=self._tracer)
        if action:
            self.bind(on_release=lambda _: action())

    def _tracer(self, *_):
        bas = sp(16) if self._legende.text else 0
        self._legende.size = (self.width, bas)
        self._legende.pos = self.pos
        x, y = self.center_x, self.y + bas + (self.height - bas) / 2
        r = min(self.width, self.height - bas) * 0.3
        self.canvas.before.clear()
        with self.canvas.before:
            if self.state == "down":
                Color(*TOUCHE)
                SmoothEllipse(pos=(x - r * 1.6, y - r * 1.6), size=(r * 3.2, r * 3.2))
            Color(*self.couleur)
            self._dessin(x, y, r)

    @staticmethod
    def _pause(x, y, r):
        for cote in (-0.75, 0.2):
            SmoothRoundedRectangle(
                pos=(x + cote * r, y - r * 0.85), size=(r * 0.55, r * 1.7), radius=[r * 0.12]
            )

    @staticmethod
    def _lecture(x, y, r):
        SmoothTriangle(points=(
            x - r * 0.65, y - r * 0.95, x - r * 0.65, y + r * 0.95, x + r, y,
        ))

    @classmethod
    def _arc(cls, x, y, r, debut, fin, sens):
        """Un arc fléché. Angles depuis le haut, dans le sens des aiguilles."""
        rayon, trait = r * 0.8, max(1.2, r * 0.1)
        SmoothLine(circle=(x, y, rayon, debut, fin, 40), width=trait)
        angle = math.radians(fin if sens > 0 else debut)
        px, py = x + rayon * math.sin(angle), y + rayon * math.cos(angle)
        tx, ty = sens * math.cos(angle), -sens * math.sin(angle)
        nx, ny, t = -ty, tx, r * 0.45
        SmoothTriangle(points=(
            px + tx * t * 1.2, py + ty * t * 1.2,
            px + nx * t, py + ny * t, px - nx * t, py - ny * t,
        ))

    @classmethod
    def _nouvelle(cls, x, y, r):
        cls._arc(x, y, r, 20, 310, 1)

    @classmethod
    def _annuler(cls, x, y, r):
        cls._arc(x, y - r * 0.2, r * 1.05, -75, 110, -1)

    @staticmethod
    def _reglages(x, y, r):
        """Trois curseurs."""
        trait = max(1.2, r * 0.09)
        for hauteur, place in ((0.65, 0.35), (0, -0.4), (-0.65, 0.1)):
            yy = y + hauteur * r
            SmoothLine(points=(x - r * 0.9, yy, x + r * 0.9, yy), width=trait)
            SmoothEllipse(
                pos=(x + place * r - r * 0.24, yy - r * 0.24), size=(r * 0.48, r * 0.48)
            )

    @staticmethod
    def _retour(x, y, r):
        trait = max(1.4, r * 0.12)
        SmoothLine(
            points=(x + r * 0.35, y + r * 0.75, x - r * 0.4, y, x + r * 0.35, y - r * 0.75),
            width=trait, joint="round", cap="round",
        )


class Pastille(ButtonBehavior, Label):
    """Un bouton à fond arrondi, plein quand il est choisi."""

    choisi = BooleanProperty(False)

    def __init__(self, text, action=None, choisi=False, taille=15, **options):
        options.setdefault("size_hint_y", None)
        options.setdefault("height", dp(46))
        super().__init__(text=text, font_size=sp(taille), halign="center",
                         valign="middle", **options)
        with self.canvas.before:
            self._couleur = Color(*TOUCHE)
            self._fond = SmoothRoundedRectangle(radius=[dp(10)])
        self.bind(pos=self._placer, size=self._placer,
                  choisi=self._peindre, state=self._peindre)
        self.choisi = choisi
        self._peindre()
        if action:
            self.bind(on_release=lambda _: action())

    def _placer(self, *_):
        self._fond.pos, self._fond.size = self.pos, self.size
        self.text_size = (self.width - dp(6), self.height)

    def _peindre(self, *_):
        fond = ACCENT if self.choisi else TOUCHE
        if self.state == "down":
            fond = melange(fond, TEXTE, 0.2)
        self._couleur.rgba = fond
        self.color = SOMBRE if self.choisi else TEXTE


class Repeteur(Pastille):
    """Un bouton + ou − qui répète son action tant qu'on appuie."""

    def __init__(self, text, action, **options):
        super().__init__(text, taille=22, **options)
        self._action = action
        self._attente = None
        self.bind(state=self._changer)

    def _changer(self, _, etat):
        if self._attente:
            self._attente.cancel()
            self._attente = None
        if etat == "down":
            self._action()
            self._attente = Clock.schedule_once(self._repeter, 0.45)

    def _repeter(self, _):
        self._action()
        self._attente = Clock.schedule_once(self._repeter, 0.09)


class Compteur(BoxLayout):
    """− valeur +"""

    valeur = NumericProperty(0)

    def __init__(self, valeur, mini, maxi, pas, ecrire, action, **options):
        super().__init__(size_hint=(None, None), size=(dp(176), dp(46)),
                         spacing=dp(4), **options)
        self.valeur, self._bornes, self._pas = valeur, (mini, maxi), pas
        self._ecrire, self._action = ecrire, action
        self._label = Label(text=ecrire(valeur), font_size=sp(16), color=TEXTE)
        bouton = {"size_hint_x": None, "width": dp(50)}
        self.add_widget(Repeteur("−", lambda: self._bouger(-pas), **bouton))
        self.add_widget(self._label)
        self.add_widget(Repeteur("+", lambda: self._bouger(pas), **bouton))

    def _bouger(self, pas):
        mini, maxi = self._bornes
        nouvelle = max(mini, min(maxi, self.valeur + pas))
        if nouvelle != self.valeur:
            self.valeur = nouvelle
            self._action(nouvelle)
            self._label.text = self._ecrire(nouvelle)


class Interrupteur(ButtonBehavior, Widget):
    actif = BooleanProperty(False)

    def __init__(self, actif, action, **options):
        super().__init__(size_hint=(None, None), size=(dp(54), dp(46)), **options)
        self.actif = actif
        self._action = action
        self.bind(pos=self._tracer, size=self._tracer, actif=self._tracer)

    def on_release(self):
        self.actif = not self.actif
        self._action(self.actif)

    def _tracer(self, *_):
        h = dp(30)
        x, y = self.x, self.center_y - h / 2
        rond = h - dp(8)
        self.canvas.clear()
        with self.canvas:
            Color(*(ACCENT if self.actif else TOUCHE))
            SmoothRoundedRectangle(pos=(x, y), size=(self.width, h), radius=[h / 2])
            Color(*(SOMBRE if self.actif else DISCRET))
            bout = self.right - rond - dp(4) if self.actif else x + dp(4)
            SmoothEllipse(pos=(bout, y + dp(4)), size=(rond, rond))


class Couleur(ButtonBehavior, Widget):
    """Un rond de couleur, cerclé quand il est choisi."""

    choisi = BooleanProperty(False)
    couleur = StringProperty("#FFFFFF")

    def __init__(self, couleur, choisi, action, **options):
        super().__init__(size_hint_y=None, height=dp(46), couleur=couleur,
                         choisi=choisi, **options)
        self.bind(pos=self._tracer, size=self._tracer, choisi=self._tracer)
        self.bind(on_release=lambda _: action(couleur))

    def _tracer(self, *_):
        r = min(self.width, self.height) / 2 - dp(6)
        self.canvas.clear()
        with self.canvas:
            Color(*get_color_from_hex(self.couleur))
            SmoothEllipse(pos=(self.center_x - r, self.center_y - r), size=(2 * r, 2 * r))
            if self.choisi:
                Color(*TEXTE)
                Line(circle=(self.center_x, self.center_y, r + dp(3.5)), width=dp(1.3))
