[app]
# Apostrophe typographique obligatoire : Android refuse l'apostrophe droite.
title = Pendule d’échecs
package.name = penduleechecs
package.domain = fr.jeu
version = 1.0

source.dir = .
source.include_exts = py,png,wav
source.exclude_dirs = tests, outils, bin, .venv, .pytest_cache

requirements = python3,kivy

# Le téléphone est posé à plat, chaque joueur devant un petit côté.
orientation = portrait
fullscreen = 1

icon.filename = %(source.dir)s/images/icone.png
icon.adaptive_foreground.filename = %(source.dir)s/images/icone_avant.png
icon.adaptive_background.filename = %(source.dir)s/images/icone_fond.png
presplash.filename = %(source.dir)s/images/accueil.png
android.presplash_color = #14161A

android.permissions = android.permission.VIBRATE
android.api = 35
android.minapi = 26
android.ndk_api = 26
# arm64-v8a : téléphones ; x86_64 : émulateur.
android.archs = arm64-v8a, x86_64
android.allow_backup = True

# Le SDK de la machine, vu à travers des liens (Buildozer attend un dossier « tools »).
android.sdk_path = /home/kuk/.local/share/pendule-echecs/sdk
android.ndk_path = /home/kuk/Android/Sdk/ndk/28.2.13676358
android.skip_update = True

# python-for-android, version 2026.05.09
p4a.source_dir = /home/kuk/.local/share/pendule-echecs/python-for-android

[buildozer]
log_level = 2
warn_on_root = 1
# Hors du projet : le « é » du dossier jeu_échec gêne les compilateurs.
build_dir = /home/kuk/.local/share/pendule-echecs/build
bin_dir = /home/kuk/.local/share/pendule-echecs/bin
