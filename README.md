# Pendule d'échecs

Une pendule de jeu pour smartphone Android, écrite en Python avec [Kivy](https://kivy.org).

## Jouer

1. Posez le téléphone à plat à côté de l'échiquier, **bord long contre le plateau** :
   chaque joueur a une moitié d'écran devant lui, chiffres tournés vers lui.
2. Celui qui a les **Noirs** touche sa moitié : le temps des Blancs descend.
3. Ensuite, chacun touche **sa moitié dès qu'il a joué**. La moitié colorée est celle
   du joueur qui réfléchit.

La barre du milieu sert à mettre en pause. En pause, on peut reprendre, **annuler** le
dernier toucher (si quelqu'un a appuyé trop vite), relancer une partie ou ouvrir les réglages.

L'écran reste allumé pendant la partie. Un appel ou un changement d'application met en pause.

## Réglages

| Groupe | Ce qu'on peut changer |
|---|---|
| **Cadence** | 12 cadences toutes prêtes, ou la vôtre : mode, minutes, secondes, bonus, temps différent pour chaque joueur, fin ou non à la chute du drapeau |
| **Rythme** | objectif de secondes par coup (barre qui se vide et signal), seuil d'alerte, tic-tac (jamais, en alerte, toujours) |
| **Joueurs** | noms et couleurs |
| **Sons et vibrations** | son à chaque coup, alertes, vibrations |
| **Écran** | toucher sa moitié ou n'importe où, sens des chiffres, dixièmes, nombre de coups et moyenne |

Les modes :

- **Sans bonus** : le temps descend, c'est tout ;
- **Fischer** : le bonus est ajouté après chaque coup ;
- **Bronstein** : le temps du coup est rendu, dans la limite du bonus ;
- **Délai** : la pendule attend le bonus avant de descendre ;
- **Sablier** : le temps que vous dépensez va à l'adversaire ;
- **Par coup** : le même temps pour chaque coup. Trop lent : perdu.

L'alerte ne couvre jamais plus du dernier tiers du temps de départ (10 s pour une partie de 30 s).

## Installer sur le téléphone

Copiez `PenduleEchecs.apk` sur le téléphone et ouvrez-le (acceptez l'installation
d'applications inconnues). Ou, par câble USB avec le débogage USB activé :

```bash
adb install -r PenduleEchecs.apk
```

Il faut Android 8 ou plus récent, sur un téléphone 64 bits.

## Essayer et modifier sur l'ordinateur

```bash
.venv/bin/python main.py
```

L'application s'ouvre dans une fenêtre en forme de téléphone, la souris remplace le doigt.

Les tests du moteur et des réglages :

```bash
.venv/bin/python -m pytest
```

| Fichier | Rôle |
|---|---|
| `pendule.py` | le moteur : temps, modes, tic-tac (Python pur, testé) |
| `reglages.py` | valeurs par défaut, cadences toutes prêtes, enregistrement |
| `ecran_jeu.py` | l'écran de jeu |
| `ecran_reglages.py` | la page de réglages |
| `composants.py` | couleurs, boutons, icônes |
| `retours.py` | sons et vibrations |
| `main.py` | le démarrage |
| `outils/` | fabrique les sons et les images |

Pour ajouter une cadence toute prête, complétez la liste `CADENCES` de `reglages.py`.

## Fabriquer l'APK

```bash
./compiler.sh
```

La première compilation est longue, les suivantes sont rapides. Le script utilise ce qui est
installé sur cette machine, sans droits d'administrateur :

- `.venv` : Kivy et Buildozer ;
- `~/.local/jdk-17` : Java ;
- `~/Android/Sdk` : le SDK Android, avec le NDK 28.2 (2,2 Go) ;
- `~/.local/share/pendule-echecs` : autoconf, automake, libtool, cmake, python-for-android et
  les fichiers de compilation. Ce dossier est hors du projet car le « é » de `jeu_échec`
  gêne les compilateurs.

Pour l'installer sur une autre machine, adaptez les chemins de `buildozer.spec` et de `compiler.sh`,
et corrigez python-for-android 2026.05.09 : dans `pythonforandroid/build.py`, ajoutez `'--clear'`
à l'appel `'-m', 'venv', 'venv'`. Sans cela, la compilation pour deux architectures échoue.

L'APK est signé avec `~/.android/debug.keystore`. Gardez ce fichier : une mise à jour doit
être signée avec la même clé.
