"""Le moteur de la pendule : du Python pur, sans écran ni son.

Les deux joueurs sont numérotés 0 et 1. Toutes les durées sont en secondes.
L'heure est toujours passée en argument (`t`), ce qui rend le moteur testable.
"""

import math

# Modes de bonus
SEC = "sec"              # aucun bonus
FISCHER = "fischer"      # bonus ajouté après chaque coup
BRONSTEIN = "bronstein"  # temps du coup rendu, dans la limite du bonus
DELAI = "delai"          # la pendule attend le bonus avant de descendre
SABLIER = "sablier"      # le temps que je dépense va à l'adversaire
PAR_COUP = "par_coup"    # le temps repart à zéro à chaque coup

# États de la partie
PRET = "pret"
EN_COURS = "en_cours"
PAUSE = "pause"
FINI = "fini"


class Pendule:
    def __init__(self, temps=(300, 300), bonus=(0, 0), mode=SEC, arret_au_drapeau=True):
        self.temps = tuple(temps)
        self.bonus = tuple(bonus)
        self.mode = mode
        self.arret_au_drapeau = arret_au_drapeau
        self.nouvelle()

    def nouvelle(self):
        """Remet la pendule à zéro."""
        self.etat = PRET
        self.actif = None        # joueur dont le temps descend
        self.perdant = None      # joueur dont le drapeau est tombé
        self.coups = [0, 0]
        self.depense = [0.0, 0.0]  # temps de réflexion total de chacun
        self._reserve = [float(x) for x in self.temps]  # temps au début du coup
        self._ecoule = 0.0       # temps du coup déjà compté avant une pause
        self._depart = 0.0       # heure du dernier démarrage
        self._historique = []

    # --- Lecture -----------------------------------------------------------

    def temps_du_coup(self, t):
        """Durée du coup en cours."""
        if self.etat == EN_COURS:
            return self._ecoule + max(0.0, t - self._depart)
        return self._ecoule

    def restant(self, joueur, t):
        """Temps restant d'un joueur, négatif si l'on joue après le drapeau."""
        reserve = self._reserve[joueur]
        if self.actif is None:
            return reserve
        coup = self.temps_du_coup(t)
        if joueur != self.actif:
            return reserve + coup if self.mode == SABLIER else reserve
        if self.mode == DELAI:
            coup = max(0.0, coup - self.bonus[joueur])
        restant = reserve - coup
        return max(0.0, restant) if self.arret_au_drapeau else restant

    def delai_restant(self, t):
        """Secondes d'attente avant que le temps du joueur actif ne descende."""
        if self.mode != DELAI or self.actif is None:
            return 0.0
        return max(0.0, self.bonus[self.actif] - self.temps_du_coup(t))

    def moyenne(self, joueur):
        """Durée moyenne d'un coup, ou None avant le premier coup."""
        if not self.coups[joueur]:
            return None
        return self.depense[joueur] / self.coups[joueur]

    @property
    def peut_annuler(self):
        return bool(self._historique) and self.etat in (PAUSE, FINI)

    # --- Actions -----------------------------------------------------------

    def toucher(self, joueur, t):
        """Le joueur vient de jouer. Renvoie True si la main a changé.

        Au départ, celui qui a les Noirs touche : le temps des Blancs descend.
        """
        if self.etat == PRET:
            self.actif = 1 - joueur
            self._depart = t
            self.etat = EN_COURS
            return True
        if self.etat != EN_COURS or joueur != self.actif:
            return False
        if self.actualiser(t):
            return False

        coup = self.temps_du_coup(t)
        self._historique.append(
            (joueur, coup, list(self._reserve), list(self.coups), list(self.depense))
        )
        self._reserve[joueur] = self._apres_coup(joueur, coup)
        if self.mode == SABLIER:
            self._reserve[1 - joueur] += coup
        self.coups[joueur] += 1
        self.depense[joueur] += coup
        self.actif = 1 - joueur
        self._ecoule = 0.0
        self._depart = t
        return True

    def _apres_coup(self, joueur, coup):
        reserve, bonus = self._reserve[joueur], self.bonus[joueur]
        if self.mode == FISCHER:
            return reserve - coup + bonus
        if self.mode in (BRONSTEIN, DELAI):
            return reserve - max(0.0, coup - bonus)
        if self.mode == PAR_COUP:
            return float(self.temps[joueur])
        return reserve - coup

    def actualiser(self, t):
        """Fait tomber le drapeau si besoin. Renvoie True s'il vient de tomber."""
        if self.etat != EN_COURS or self.perdant is not None:
            return False
        if self.restant(self.actif, t) > 0:
            return False
        self.perdant = self.actif
        if not self.arret_au_drapeau:
            return False
        self._ecoule = self.temps_du_coup(t)
        self.etat = FINI
        return True

    def pause(self, t):
        if self.etat == EN_COURS and not self.actualiser(t):
            self._ecoule = self.temps_du_coup(t)
            self.etat = PAUSE

    def reprendre(self, t):
        if self.etat == PAUSE:
            self._depart = t
            self.etat = EN_COURS

    def annuler(self):
        """Rend la main au joueur précédent, pendule en pause."""
        if not self.peut_annuler:
            return False
        self.actif, self._ecoule, self._reserve, self.coups, self.depense = (
            self._historique.pop()
        )
        self.perdant = None
        self.etat = PAUSE
        return True


class TicTac:
    """Le rythme : un battement par seconde, qui s'emballe à la fin."""

    def __init__(self):
        self._prochain = 1.0

    def nouveau_coup(self):
        self._prochain = 1.0

    @staticmethod
    def intervalle(restant, seuil):
        if restant <= seuil / 2:
            return 0.25
        if restant <= seuil:
            return 0.5
        return 1.0

    def battre(self, temps_du_coup, restant, seuil):
        """Renvoie True s'il faut faire « tic » maintenant."""
        if temps_du_coup < self._prochain:
            return False
        pas = self.intervalle(restant, seuil)
        self._prochain += pas
        if self._prochain <= temps_du_coup:  # retard : on ne rattrape pas
            self._prochain = temps_du_coup + pas
        return True


def seuil_effectif(seuil, temps_initial):
    """L'alerte ne couvre jamais plus du dernier tiers du temps de départ."""
    return min(seuil, temps_initial / 3)


def format_temps(secondes, dixiemes=False):
    """1:05:09, 5:09, ou 9,8 avec les dixièmes. On arrondit vers le haut."""
    if secondes < 0:
        return "-" + format_temps(-secondes)
    if dixiemes and secondes < 60:
        total = math.ceil(round(secondes * 10, 6))
        if total < 600:
            return f"{total // 10},{total % 10}"
    total = math.ceil(round(secondes, 6))
    heures, reste = divmod(total, 3600)
    minutes, sec = divmod(reste, 60)
    if heures:
        return f"{heures}:{minutes:02d}:{sec:02d}"
    return f"{minutes}:{sec:02d}"


def format_duree(secondes):
    """Durée en toutes lettres courtes : 45 s, 3 min, 1 min 30, 1 h 15."""
    secondes = int(secondes)
    heures, reste = divmod(secondes, 3600)
    minutes, sec = divmod(reste, 60)
    if heures:
        return f"{heures} h {minutes:02d}" if minutes else f"{heures} h"
    if minutes:
        return f"{minutes} min {sec:02d}" if sec else f"{minutes} min"
    return f"{sec} s"
