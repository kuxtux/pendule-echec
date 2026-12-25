"""L'écran des réglages : une longue page à faire défiler, enregistrée au fur et à mesure."""

from kivy.clock import Clock
from kivy.effects.scroll import ScrollEffect
from kivy.graphics import Color, Rectangle, SmoothRoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

import pendule as p
from composants import (
    ACCENT, Compteur, Couleur, DISCRET, FOND, Icone, Interrupteur, PANNEAU, Pastille,
    TEXTE, TOUCHE, Texte,
)
from reglages import BORNES, CADENCES, COULEURS, MODES_AVEC_BONUS

MODES = (
    (p.SEC, "Sans bonus", "Le temps descend, c'est tout."),
    (p.FISCHER, "Fischer", "Le bonus est ajouté après chaque coup."),
    (p.BRONSTEIN, "Bronstein", "Le temps du coup est rendu, dans la limite du bonus."),
    (p.DELAI, "Délai", "La pendule attend le bonus avant de descendre."),
    (p.SABLIER, "Sablier", "Le temps que vous dépensez va à l'adversaire."),
    (p.PAR_COUP, "Par coup", "Le même temps pour chaque coup. Trop lent : perdu."),
)


class Carte(BoxLayout):
    """Un groupe de réglages sur un panneau arrondi."""

    def __init__(self, titre):
        super().__init__(orientation="vertical", size_hint_y=None,
                         padding=dp(16), spacing=dp(12))
        self.bind(minimum_height=self.setter("height"))
        with self.canvas.before:
            Color(*PANNEAU)
            self._fond = SmoothRoundedRectangle(radius=[dp(16)])
        self.bind(pos=self._placer, size=self._placer)
        self.add_widget(Texte(titre, 18, ACCENT, bold=True))

    def _placer(self, *_):
        self._fond.pos, self._fond.size = self.pos, self.size

    def note(self, texte):
        self.add_widget(Texte(texte, 14, DISCRET))

    def ligne(self, texte, widget):
        """Un intitulé à gauche, le réglage à droite."""
        ligne = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        titre = Label(text=texte, font_size=sp(16), color=TEXTE, halign="left",
                      valign="middle")
        titre.bind(size=lambda label, taille: setattr(label, "text_size", taille))
        ligne.add_widget(titre)
        ligne.add_widget(widget)
        self.add_widget(ligne)

    def grille(self, widgets, colonnes, hauteur=46):
        grille = GridLayout(cols=colonnes, spacing=dp(8), size_hint_y=None,
                            row_default_height=dp(hauteur), row_force_default=True)
        grille.bind(minimum_height=grille.setter("height"))
        for widget in widgets:
            grille.add_widget(widget)
        self.add_widget(grille)


class EcranReglages(Screen):
    def __init__(self, reglages, fermer, **options):
        super().__init__(**options)
        self._reglages = reglages
        self.partie_en_cours = False

        with self.canvas.before:
            Color(*FOND)
            fond = Rectangle()
        self.bind(pos=lambda _, pos: setattr(fond, "pos", pos),
                  size=lambda _, taille: setattr(fond, "size", taille))

        colonne = BoxLayout(orientation="vertical", padding=(0, dp(40), 0, 0))
        entete = BoxLayout(size_hint_y=None, height=dp(56), padding=(dp(4), 0))
        entete.add_widget(Icone("retour", action=fermer, size_hint_x=None, width=dp(56)))
        titre = Texte("Réglages", 22, bold=True, pos_hint={"center_y": 0.5})
        entete.add_widget(titre)
        colonne.add_widget(entete)

        # Sans rebond en bout de page : il ferait toucher le bouton d'à côté.
        self._defilement = ScrollView(do_scroll_x=False, bar_width=dp(3),
                                      scroll_distance=dp(12), scroll_timeout=150,
                                      effect_cls=ScrollEffect)
        self._page = BoxLayout(orientation="vertical", size_hint_y=None,
                               padding=(dp(12), dp(4), dp(12), dp(40)), spacing=dp(12))
        self._page.bind(minimum_height=self._page.setter("height"))
        self._defilement.add_widget(self._page)
        colonne.add_widget(self._defilement)
        self.add_widget(colonne)

    def on_pre_enter(self, *_):
        self.reconstruire()
        self._defilement.scroll_y = 1

    # --- Construction ------------------------------------------------------

    def reconstruire(self, *_):
        """Refait la page (des lignes apparaissent selon les choix)."""
        cache = self._page.height - self._defilement.height
        decalage = (1 - self._defilement.scroll_y) * cache
        self._page.clear_widgets()
        for carte in (self._cadence(), self._rythme(), self._joueurs(),
                      self._sons(), self._ecran()):
            self._page.add_widget(carte)
        self._page.add_widget(self._bouton_defaut())
        Clock.schedule_once(lambda _: self._defiler(decalage), 0)

    def _defiler(self, decalage):
        cache = self._page.height - self._defilement.height
        if cache > 0:
            self._defilement.scroll_y = max(0.0, min(1.0, 1 - decalage / cache))

    def _changer(self, cle, valeur, reconstruire=False):
        self._reglages[cle] = valeur
        if reconstruire:
            self.reconstruire()
        else:
            self._marquer_cadence()

    def _segments(self, cle, choix, colonnes=None, reconstruire=False):
        """Des boutons dont un seul est choisi. Renvoie la liste à mettre en grille."""
        boutons = []

        def choisir(valeur, bouton):
            for autre in boutons:
                autre.choisi = autre is bouton
            self._changer(cle, valeur, reconstruire)

        for valeur, texte in choix:
            bouton = Pastille(texte, choisi=self._reglages[cle] == valeur)
            bouton.bind(on_release=lambda b, v=valeur: choisir(v, b))
            boutons.append(bouton)
        return boutons

    def _bascule(self, cle, reconstruire=False):
        return Interrupteur(
            self._reglages[cle], lambda actif: self._changer(cle, actif, reconstruire)
        )

    def _compteur(self, cle, pas, ecrire):
        mini, maxi = BORNES[cle]
        return Compteur(self._reglages[cle], mini, maxi, pas, ecrire,
                        lambda valeur: self._changer(cle, valeur))

    # --- Cartes ------------------------------------------------------------

    def _cadence(self):
        r, carte = self._reglages, Carte("Cadence")
        if self.partie_en_cours:
            carte.note("Une partie est en cours : la cadence changera à la prochaine.")

        self._cadences = [
            Pastille(nom, lambda c=cadence: self._choisir_cadence(c))
            for nom, *cadence in CADENCES
        ]
        self._marquer_cadence()
        carte.grille(self._cadences, 3)

        carte.add_widget(Texte("Ou composez la vôtre", 16))
        carte.grille(self._segments("mode", [m[:2] for m in MODES], reconstruire=True), 3)
        carte.note(next(texte for mode, _, texte in MODES if mode == r["mode"]))
        carte.ligne("Même temps pour les deux", self._bascule("meme_temps", True))
        for joueur in (0,) if r["meme_temps"] else (0, 1):
            if not r["meme_temps"]:
                carte.add_widget(Texte(r[f"nom_{joueur}"], 16, bold=True))
            self._lignes_temps(carte, joueur)
        if r["mode"] != p.PAR_COUP:
            carte.ligne("Finir au drapeau", self._bascule("arret_au_drapeau"))
        return carte

    def _lignes_temps(self, carte, joueur):
        r, cle = self._reglages, f"temps_{joueur}"
        mini, maxi = BORNES[cle]
        minutes, secondes = divmod(r[cle], 60)
        parts = {"minutes": minutes, "secondes": secondes}

        def changer(unite, valeur):
            parts[unite] = valeur
            total = parts["minutes"] * 60 + parts["secondes"]
            self._changer(cle, max(mini, min(maxi, total)))

        carte.ligne("Minutes", Compteur(minutes, 0, maxi // 60, 1, str,
                                        lambda v: changer("minutes", v)))
        carte.ligne("Secondes", Compteur(secondes, 0, 55, 5, str,
                                         lambda v: changer("secondes", v)))
        if r["mode"] in MODES_AVEC_BONUS:
            carte.ligne("Bonus par coup", self._compteur(f"bonus_{joueur}", 1, "{} s".format))

    def _marquer_cadence(self):
        """Met en valeur la cadence toute prête qui correspond aux réglages."""
        c = self._reglages.cadence()
        for bouton, (_, temps, bonus, mode) in zip(self._cadences, CADENCES):
            bouton.choisi = (c["temps"], c["bonus"], c["mode"]) == (
                (temps, temps), (bonus, bonus), mode)

    def _choisir_cadence(self, cadence):
        self._reglages.choisir_cadence(*cadence)
        self.reconstruire()

    def _rythme(self):
        carte = Carte("Rythme")
        carte.ligne("Objectif par coup", self._compteur(
            "objectif_coup", 5, lambda v: f"{v} s" if v else "aucun"))
        carte.note("Une barre se vide pendant la réflexion, et un signal sonne "
                   "si l'objectif est dépassé. On ne perd pas pour autant.")
        carte.ligne("Alerte sous", self._compteur("seuil_alerte", 5, "{} s".format))
        carte.add_widget(Texte("Tic-tac", 16))
        carte.grille(self._segments("tictac", (
            ("jamais", "Jamais"), ("fin", "En alerte"), ("toujours", "Toujours"))), 3)
        carte.note("Il accélère quand le temps vient à manquer.")
        return carte

    def _joueurs(self):
        carte = Carte("Joueurs")
        for joueur, place in ((0, "En bas"), (1, "En haut")):
            champ = TextInput(
                text=self._reglages[f"nom_{joueur}"], multiline=False, font_size=sp(16),
                size_hint=(None, None), size=(dp(176), dp(46)), padding=(dp(12), dp(12)),
                background_normal="", background_active="", background_color=TOUCHE,
                foreground_color=TEXTE, cursor_color=ACCENT,
            )
            champ.bind(text=lambda _, texte, j=joueur: self._changer(
                f"nom_{j}", texte.strip()[:20] or f"Joueur {j + 1}"))
            carte.ligne(place, champ)
            carte.grille(self._couleurs(joueur), len(COULEURS))
        return carte

    def _couleurs(self, joueur):
        ronds = []

        def choisir(couleur):
            for rond in ronds:
                rond.choisi = rond.couleur == couleur
            self._changer(f"couleur_{joueur}", couleur)

        for couleur in COULEURS:
            choisi = couleur == self._reglages[f"couleur_{joueur}"]
            ronds.append(Couleur(couleur, choisi, choisir))
        return ronds

    def _sons(self):
        carte = Carte("Sons et vibrations")
        carte.ligne("Son à chaque coup", self._bascule("son_coup"))
        carte.ligne("Alertes sonores", self._bascule("son_alertes"))
        carte.ligne("Vibrations", self._bascule("vibration"))
        return carte

    def _ecran(self):
        carte = Carte("Écran")
        carte.add_widget(Texte("Après son coup, on touche", 16))
        carte.grille(self._segments("zone", (
            ("moitie", "Sa moitié"), ("ecran", "N'importe où"))), 2)
        carte.add_widget(Texte("Sens des chiffres", 16))
        carte.grille(self._segments("sens", (
            ("face", "Face à chacun"), ("meme", "Même sens"))), 2)
        carte.ligne("Dixièmes en alerte", self._bascule("dixiemes"))
        carte.ligne("Nombre de coups et moyenne", self._bascule("compteur"))
        return carte

    def _bouton_defaut(self):
        bouton = Pastille("Remettre les réglages d'origine")

        def appuyer(_):
            if bouton.choisi:
                self._reglages.remettre_par_defaut()
                self.reconstruire()
            else:
                bouton.choisi = True
                bouton.text = "Toucher encore pour confirmer"

        bouton.bind(on_release=appuyer)
        return bouton
