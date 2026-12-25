"""L'écran de jeu : une moitié par joueur, et une barre de boutons au milieu."""

from time import monotonic

from kivy.clock import Clock
from kivy.graphics import (
    Color, PopMatrix, PushMatrix, Rectangle, Rotate, SmoothRoundedRectangle,
)
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.utils import get_color_from_hex

import pendule as p
from composants import DISCRET, FOND, Icone, PANNEAU, ROUGE, SOMBRE, TEXTE, melange

IMAGES_PAR_SECONDE = 30


def largeur_en_em(texte):
    """Largeur approximative d'un temps, en proportion de la taille des chiffres."""
    return sum(0.3 if c in ":,-" else 0.58 for c in texte)


class Moitie(FloatLayout):
    """La zone d'un joueur. Elle peut être retournée pour lui faire face."""

    def __init__(self, joueur, **options):
        super().__init__(**options)
        self.joueur = joueur
        self._barre_part = None
        with self.canvas.before:
            PushMatrix()
            self._rotation = Rotate(angle=0, axis=(0, 0, 1))
            self._couleur_fond = Color(*PANNEAU)
            self._fond = Rectangle()
            self._couleur_piste = Color(*TEXTE)
            self._piste = SmoothRoundedRectangle(radius=[dp(5)])
            self._couleur_barre = Color(*TEXTE)
            self._barre = SmoothRoundedRectangle(radius=[dp(5)])
        with self.canvas.after:
            PopMatrix()

        self.nom = Label(font_size=sp(20), bold=True, shorten=True, halign="center",
                         valign="middle", size_hint=(None, None))
        self.temps = Label(bold=True, size_hint=(None, None))
        self.info = Label(font_size=sp(16), halign="center", valign="middle",
                          size_hint=(None, None))
        for label in (self.nom, self.temps, self.info):
            self.add_widget(label)
        self.bind(pos=self._placer, size=self._placer)

    def tourner(self, angle):
        self._rotation.angle = angle

    def _placer(self, *_):
        self._rotation.origin = self.center
        self._fond.pos, self._fond.size = self.pos, self.size
        # De haut en bas : la barre, le nom, le temps (toute la place libre), l'info.
        # Le bord reste libre : l'encoche de la caméra peut s'y trouver.
        marge, bord = dp(16), min(dp(44), self.height * 0.12)
        largeur = self.width - 2 * marge
        self.nom.size = self.nom.text_size = (largeur, sp(30))
        self.nom.pos = (self.x + marge, self.top - dp(26) - self.nom.height)
        self.info.size = self.info.text_size = (largeur, sp(48))
        self.info.pos = (self.x + marge, self.y + bord)
        self.temps.pos = (self.x + marge, self.info.top)
        self.temps.size = (largeur, max(1, self.nom.y - self.info.top))
        self.barre(self._barre_part)
        self._ajuster()

    def _ajuster(self):
        em = largeur_en_em(self.temps.text or "0:00")
        self.temps.font_size = min(self.temps.width / em, self.temps.height * 0.8)

    def ecrire_temps(self, texte):
        if texte != self.temps.text:
            self.temps.text = texte
            self._ajuster()

    def barre(self, part):
        """La barre de rythme, de 0 (vide) à 1 (pleine). None : pas de barre."""
        self._barre_part = part
        # Kivy garde le dessin d'un rectangle de taille nulle : on joue sur l'opacité.
        self._couleur_piste.a = 0 if part is None else 0.2
        self._couleur_barre.a = 1 if part else 0
        for rectangle, pleine in ((self._piste, 1), (self._barre, part or 0)):
            largeur = max(dp(10), (self.width - dp(32)) * pleine)
            rectangle.size = (largeur, dp(10))
            rectangle.pos = (self.center_x - largeur / 2, self.top - dp(20))

    def peindre(self, fond, chiffres, textes, barre):
        self._couleur_fond.rgba = fond
        self._couleur_barre.rgb = self._couleur_piste.rgb = barre[:3]
        self.temps.color = chiffres
        self.nom.color = self.info.color = textes


class EcranJeu(Screen):
    def __init__(self, reglages, retours, ouvrir_reglages, **options):
        super().__init__(**options)
        self._reglages, self._retours = reglages, retours
        self.pendule = p.Pendule(**reglages.cadence())
        self._tictac = p.TicTac()
        self._tic = False
        self._remettre_signaux()

        colonne = BoxLayout(orientation="vertical")
        self.moities = [Moitie(0), Moitie(1)]
        self._boutons = BoxLayout(size_hint_y=None, height=dp(76), padding=(dp(8), dp(4)))
        colonne.add_widget(self.moities[1])  # en haut
        colonne.add_widget(self._boutons)
        colonne.add_widget(self.moities[0])  # en bas
        self.add_widget(colonne)

        self._icones = {
            "pause": Icone("pause", "Pause", self.pause),
            "lecture": Icone("lecture", "Reprendre", self.reprendre),
            "annuler": Icone("annuler", "Annuler", self.annuler),
            "nouvelle": Icone("nouvelle", "Nouvelle", self.nouvelle),
            "reglages": Icone("reglages", "Réglages", ouvrir_reglages),
        }
        self.appliquer_reglages()
        Clock.schedule_interval(self._image, 1 / IMAGES_PAR_SECONDE)

    # --- Actions -----------------------------------------------------------

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        if touch.is_mouse_scrolling:
            return False
        for moitie in self.moities:
            if moitie.collide_point(*touch.pos):
                self._toucher(moitie.joueur)
                return True
        return False

    def _toucher(self, joueur):
        if self._reglages["zone"] == "ecran" and self.pendule.etat == p.EN_COURS:
            joueur = self.pendule.actif
        t = monotonic()
        if self.pendule.toucher(joueur, t):
            if self._reglages["son_coup"]:
                self._retours.son(f"coup_{joueur}")
            self._vibrer(25)
            self._nouveau_tour()
        elif self.pendule.etat == p.FINI and self.pendule.actif == joueur:
            self._drapeau()  # touché une fraction de seconde trop tard
        self._montrer_boutons()
        self._image(0)

    def _nouveau_tour(self):
        self._tictac.nouveau_coup()
        self._depassement_signale = False

    def _remettre_signaux(self):
        self._nouveau_tour()
        self._alerte_donnee = [False, False]
        self._drapeau_signale = False

    def pause(self):
        etait_en_cours = self.pendule.etat == p.EN_COURS
        self.pendule.pause(monotonic())
        if etait_en_cours and self.pendule.etat == p.FINI:
            self._drapeau()
        self._montrer_boutons()
        self._image(0)

    def reprendre(self):
        self.pendule.reprendre(monotonic())
        self._montrer_boutons()

    def annuler(self):
        if self.pendule.annuler():
            self._remettre_signaux()
        self._montrer_boutons()
        self._image(0)

    def nouvelle(self):
        self.pendule = p.Pendule(**self._reglages.cadence())
        self._remettre_signaux()
        self._montrer_boutons()
        self._image(0)

    def appliquer_reglages(self):
        """Au retour des réglages. Une partie commencée garde sa cadence."""
        if self.pendule.etat == p.PRET:
            self.pendule = p.Pendule(**self._reglages.cadence())
        self.moities[1].tourner(180 if self._reglages["sens"] == "face" else 0)
        self._montrer_boutons()
        self._image(0)

    # --- Affichage ---------------------------------------------------------

    def _montrer_boutons(self):
        noms = {
            p.PRET: ["reglages"],
            p.EN_COURS: ["pause"],
            p.PAUSE: ["lecture", "annuler", "nouvelle", "reglages"],
            p.FINI: ["annuler", "nouvelle", "reglages"],
        }[self.pendule.etat]
        if not self.pendule.peut_annuler and "annuler" in noms:
            noms.remove("annuler")
        voulus = [self._icones[nom] for nom in noms]
        if voulus == self._boutons.children[::-1]:
            return
        self._boutons.clear_widgets()
        # Un seul bouton : on le garde étroit pour éviter les touchers par erreur.
        seul = len(voulus) == 1
        if seul:
            self._boutons.add_widget(FloatLayout())
        for icone in voulus:
            icone.size_hint_x = None if seul else 1
            icone.width = dp(96)
            self._boutons.add_widget(icone)
        if seul:
            self._boutons.add_widget(FloatLayout())

    def _image(self, _):
        t = monotonic()
        if self.pendule.actualiser(t):
            self._drapeau()
            self._montrer_boutons()
        if self.pendule.etat == p.EN_COURS:
            self._rythme(t)
        for moitie in self.moities:
            self._dessiner(moitie, t)

    def _seuil(self, joueur):
        return p.seuil_effectif(self._reglages["seuil_alerte"], self.pendule.temps[joueur])

    def _objectif(self):
        """Durée représentée par la barre de rythme, 0 s'il n'y en a pas."""
        if self.pendule.mode == p.PAR_COUP and self.pendule.actif is not None:
            return self.pendule.temps[self.pendule.actif]
        return self._reglages["objectif_coup"]

    def _dessiner(self, moitie, t):
        joueur, pendule, reglages = moitie.joueur, self.pendule, self._reglages
        couleur = get_color_from_hex(reglages[f"couleur_{joueur}"])
        restant = pendule.restant(joueur, t)
        actif = joueur == pendule.actif
        alerte = restant <= self._seuil(joueur) and pendule.etat != p.PRET
        perdu = joueur == pendule.perdant

        moitie.nom.text = reglages[f"nom_{joueur}"]
        moitie.ecrire_temps(p.format_temps(restant, reglages["dixiemes"] and alerte))
        moitie.info.text = self._info(joueur, t)

        if perdu or (actif and alerte):
            fond = ROUGE if perdu or pendule.etat == p.EN_COURS else melange(FOND, ROUGE, 0.6)
            moitie.peindre(fond, TEXTE, TEXTE, TEXTE)
        elif actif and pendule.etat != p.FINI:
            fond = couleur if pendule.etat == p.EN_COURS else melange(FOND, couleur, 0.6)
            moitie.peindre(fond, SOMBRE, SOMBRE, SOMBRE)
        else:
            moitie.peindre(PANNEAU, ROUGE if alerte else couleur, DISCRET, TEXTE)

        objectif = self._objectif()
        part = None
        if actif and objectif and pendule.etat in (p.EN_COURS, p.PAUSE):
            part = max(0.0, 1 - pendule.temps_du_coup(t) / objectif)
        moitie.barre(part)

    def _info(self, joueur, t):
        pendule = self.pendule
        if pendule.etat == p.PRET:
            return f"{self._reglages.nom_cadence(joueur)}\nLes Noirs touchent pour lancer"
        lignes = []
        if joueur == pendule.perdant:
            lignes.append("Temps écoulé")
        elif pendule.etat == p.FINI:
            lignes.append("Gagné au temps !")
        elif pendule.etat == p.PAUSE:
            lignes.append("Pause")
        elif joueur == pendule.actif and pendule.delai_restant(t) > 0:
            lignes.append(f"Départ dans {p.format_temps(pendule.delai_restant(t), True)} s")
        coups = pendule.coups[joueur]
        if self._reglages["compteur"] and coups:
            moyenne = f"{pendule.moyenne(joueur):.1f}".replace(".", ",")
            lignes.append(f"{coups} coup{'s' if coups > 1 else ''}  ·  {moyenne} s par coup")
        return "\n".join(lignes)

    # --- Rythme : sons et vibrations ---------------------------------------

    def _rythme(self, t):
        joueur = self.pendule.actif
        restant, coup = self.pendule.restant(joueur, t), self.pendule.temps_du_coup(t)
        seuil = self._seuil(joueur)
        en_alerte = restant <= seuil

        if self._tictac.battre(coup, restant, seuil) and restant > 0:
            choix = self._reglages["tictac"]
            if choix == "toujours" or (choix == "fin" and en_alerte):
                self._tic = not self._tic
                self._retours.son("tic" if self._tic else "tac")

        # Au temps par coup, l'alerte reviendrait à chaque coup : le tic-tac suffit.
        if not en_alerte:
            self._alerte_donnee[joueur] = False
        elif not self._alerte_donnee[joueur]:
            self._alerte_donnee[joueur] = True
            if self.pendule.mode != p.PAR_COUP:
                self._signaler("alerte", 80)

        objectif = self._reglages["objectif_coup"]
        if objectif and coup >= objectif and not self._depassement_signale:
            self._depassement_signale = True
            if self.pendule.mode != p.PAR_COUP:
                self._signaler("depasse", 50)

        # Sans arrêt au drapeau, on signale quand même le passage à zéro.
        if self.pendule.perdant == joueur and not self._drapeau_signale:
            self._drapeau()

    def _drapeau(self):
        self._drapeau_signale = True
        self._signaler("drapeau", 600)

    def _signaler(self, son, millisecondes):
        if self._reglages["son_alertes"]:
            self._retours.son(son)
        self._vibrer(millisecondes)

    def _vibrer(self, millisecondes):
        if self._reglages["vibration"]:
            self._retours.vibrer(millisecondes)
