import json

import pytest

import pendule as p
from reglages import CADENCES, COULEURS, DEFAUTS, Reglages, _valide


@pytest.fixture
def fichier(tmp_path):
    return str(tmp_path / "reglages.json")


def test_les_valeurs_par_defaut_sont_valides():
    assert all(_valide(cle, valeur) for cle, valeur in DEFAUTS.items())


def test_les_reglages_sont_gardes(fichier):
    reglages = Reglages(fichier)
    reglages["nom_0"] = "Zoé"
    reglages["couleur_0"] = COULEURS[2]
    assert Reglages(fichier)["nom_0"] == "Zoé"
    assert Reglages(fichier)["couleur_0"] == COULEURS[2]


@pytest.mark.parametrize("contenu", ["", "{", "[1, 2]", "null"])
def test_un_fichier_abime_est_ignore(fichier, contenu):
    with open(fichier, "w") as f:
        f.write(contenu)
    assert Reglages(fichier)["mode"] == DEFAUTS["mode"]


def test_les_valeurs_invalides_sont_ignorees(fichier):
    with open(fichier, "w") as f:
        json.dump({"temps_0": -3, "mode": "rien", "inconnu": 1, "seuil_alerte": 30,
                   "vibration": 1}, f)
    reglages = Reglages(fichier)
    assert reglages["temps_0"] == DEFAUTS["temps_0"]
    assert reglages["mode"] == DEFAUTS["mode"]
    assert reglages["vibration"] is True
    assert reglages["seuil_alerte"] == 30


def test_ecrire_une_valeur_invalide_est_refuse(fichier):
    with pytest.raises(ValueError):
        Reglages(fichier)["temps_0"] = 0


@pytest.mark.parametrize("nom, temps, bonus, mode", CADENCES)
def test_les_cadences_toutes_pretes_donnent_une_pendule(fichier, nom, temps, bonus, mode):
    reglages = Reglages(fichier)
    reglages.choisir_cadence(temps, bonus, mode)
    pendule = p.Pendule(**reglages.cadence())
    assert pendule.restant(0, 0) == pendule.restant(1, 0) == temps
    assert pendule.bonus == (bonus, bonus)


def test_nom_de_la_cadence(fichier):
    reglages = Reglages(fichier)
    assert reglages.nom_cadence(0) == "3 min + 2 s"
    reglages.choisir_cadence(10, 0, p.PAR_COUP)
    assert reglages.nom_cadence(0) == "10 s / coup"
    reglages.choisir_cadence(300, 0, p.SEC)
    reglages["meme_temps"] = False
    reglages["temps_1"] = 120
    assert reglages.nom_cadence(0) == "5 min"
    assert reglages.nom_cadence(1) == "2 min"


def test_le_bonus_est_ignore_dans_les_modes_sans_bonus(fichier):
    reglages = Reglages(fichier)
    reglages["bonus_0"] = 9
    reglages["mode"] = p.SABLIER
    assert reglages.cadence()["bonus"] == (0, 0)
