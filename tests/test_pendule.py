import pytest

import pendule as p
from pendule import Pendule, TicTac, format_duree, format_temps, seuil_effectif


def partie(mode=p.SEC, temps=60, bonus=0, **options):
    """Une partie lancée à t=0 : le joueur 1 a touché, le joueur 0 réfléchit."""
    pendule = Pendule((temps, temps), (bonus, bonus), mode, **options)
    assert pendule.toucher(1, 0)
    return pendule


def test_depart_celui_qui_touche_lance_l_autre():
    pendule = Pendule((60, 60))
    assert pendule.etat == p.PRET
    assert pendule.restant(0, 1000) == 60
    pendule.toucher(1, 1000)
    assert pendule.actif == 0
    assert pendule.coups == [0, 0]
    assert pendule.restant(0, 1004) == 56
    assert pendule.restant(1, 1004) == 60


def test_toucher_quand_ce_n_est_pas_son_tour_ne_fait_rien():
    pendule = partie()
    assert not pendule.toucher(1, 5)
    assert pendule.actif == 0
    assert pendule.restant(0, 5) == 55


@pytest.mark.parametrize("mode, bonus, coup, attendu", [
    (p.SEC, 0, 10, 50),
    (p.FISCHER, 3, 10, 53),
    (p.FISCHER, 3, 1, 62),       # on peut gagner du temps
    (p.BRONSTEIN, 3, 10, 53),
    (p.BRONSTEIN, 3, 1, 60),     # jamais plus que le temps de départ
    (p.DELAI, 3, 10, 53),
    (p.DELAI, 3, 1, 60),
    (p.SABLIER, 0, 10, 50),
    (p.PAR_COUP, 0, 10, 60),
])
def test_temps_apres_un_coup(mode, bonus, coup, attendu):
    pendule = partie(mode, bonus=bonus)
    pendule.toucher(0, coup)
    assert pendule.restant(0, coup) == attendu
    assert pendule.actif == 1


def test_delai_attend_avant_de_descendre():
    pendule = partie(p.DELAI, bonus=5)
    assert pendule.restant(0, 4) == 60
    assert pendule.delai_restant(4) == 1
    assert pendule.restant(0, 8) == 57
    assert pendule.delai_restant(8) == 0


def test_sablier_le_total_est_constant():
    pendule = partie(p.SABLIER)
    assert pendule.restant(1, 10) == 70
    for joueur, t in ((0, 10), (1, 13), (0, 20)):
        pendule.toucher(joueur, t)
        assert pendule.restant(0, t) + pendule.restant(1, t) == 120


def test_drapeau():
    pendule = partie()
    assert not pendule.actualiser(59.9)
    assert pendule.actualiser(60.1)
    assert (pendule.etat, pendule.perdant) == (p.FINI, 0)
    assert pendule.restant(0, 99) == 0
    assert not pendule.actualiser(61)  # signalé une seule fois
    assert not pendule.toucher(0, 62)


def test_toucher_trop_tard_fait_tomber_le_drapeau():
    pendule = partie(p.FISCHER, bonus=5)
    assert not pendule.toucher(0, 60.5)
    assert (pendule.etat, pendule.perdant) == (p.FINI, 0)


def test_sans_arret_le_temps_devient_negatif():
    pendule = partie(arret_au_drapeau=False)
    pendule.actualiser(65)
    assert pendule.etat == p.EN_COURS
    assert pendule.perdant == 0
    assert pendule.restant(0, 65) == -5
    assert pendule.toucher(0, 65)


def test_pause_fige_les_deux_temps():
    pendule = partie()
    pendule.pause(10)
    assert pendule.restant(0, 500) == 50
    assert not pendule.toucher(0, 500)
    pendule.reprendre(1000)
    assert pendule.restant(0, 1005) == 45
    pendule.toucher(0, 1005)
    assert pendule.depense[0] == 15


def test_annuler_rend_la_main_et_le_temps():
    pendule = partie(p.FISCHER, bonus=2)
    pendule.toucher(0, 10)
    pendule.toucher(1, 12)       # touché par erreur
    assert not pendule.annuler()  # seulement en pause
    pendule.pause(20)
    assert pendule.annuler()
    assert (pendule.actif, pendule.etat) == (1, p.PAUSE)
    assert pendule.coups == [1, 0]
    assert pendule.restant(0, 20) == 52
    assert pendule.restant(1, 20) == 58  # ses 2 s de réflexion restent comptées
    assert pendule.annuler()
    assert not pendule.annuler()


def test_annuler_efface_un_drapeau():
    pendule = partie()
    pendule.toucher(0, 10)
    pendule.actualiser(100)
    assert pendule.perdant == 1
    assert pendule.annuler()
    assert pendule.perdant is None
    assert pendule.etat == p.PAUSE


def test_temps_differents():
    pendule = Pendule((60, 300), (0, 5), p.FISCHER)
    pendule.toucher(1, 0)
    pendule.toucher(0, 10)
    pendule.toucher(1, 20)
    assert pendule.restant(0, 20) == 50
    assert pendule.restant(1, 20) == 295


def test_moyenne():
    pendule = partie()
    assert pendule.moyenne(0) is None
    for joueur, t in ((0, 4), (1, 5), (0, 11)):
        pendule.toucher(joueur, t)
    assert pendule.moyenne(0) == 5
    assert pendule.moyenne(1) == 1


def test_nouvelle_partie_efface_tout():
    pendule = partie()
    pendule.toucher(0, 10)
    pendule.nouvelle()
    assert pendule.etat == p.PRET
    assert pendule.restant(0, 99) == 60
    assert pendule.coups == [0, 0]


def battements(duree, reserve, seuil):
    tictac, instants = TicTac(), []
    for i in range(int(duree * 100) + 1):
        t = i / 100
        if tictac.battre(t, reserve - t, seuil):
            instants.append(round(t, 2))
    return instants


def test_tictac_une_fois_par_seconde():
    assert battements(5, reserve=100, seuil=10) == [1, 2, 3, 4, 5]


def test_tictac_accelere_a_la_fin():
    assert battements(4, reserve=6, seuil=4) == [1, 2, 2.5, 3, 3.5, 4]
    assert battements(5, reserve=6, seuil=4)[-5:] == [4, 4.25, 4.5, 4.75, 5]


def test_tictac_ne_rattrape_pas_un_retard():
    tictac = TicTac()
    assert tictac.battre(10, 100, 10)
    assert not tictac.battre(10.1, 100, 10)


@pytest.mark.parametrize("secondes, dixiemes, attendu", [
    (300, False, "5:00"),
    (299.2, False, "5:00"),
    (59.9, False, "1:00"),
    (3909, False, "1:05:09"),
    (9.75, True, "9,8"),
    (0, True, "0,0"),
    (0.01, True, "0,1"),
    (59.99, True, "1:00"),
    (75, True, "1:15"),
    (-5, True, "-0:05"),
])
def test_format_temps(secondes, dixiemes, attendu):
    assert format_temps(secondes, dixiemes) == attendu


@pytest.mark.parametrize("secondes, attendu", [
    (5, "5 s"), (60, "1 min"), (90, "1 min 30"), (3600, "1 h"), (4500, "1 h 15"),
])
def test_format_duree(secondes, attendu):
    assert format_duree(secondes) == attendu


def test_seuil_d_alerte_limite_au_dernier_tiers():
    assert seuil_effectif(20, 300) == 20
    assert seuil_effectif(20, 30) == 10
