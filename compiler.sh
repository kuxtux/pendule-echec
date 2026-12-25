#!/bin/bash
# Fabrique PenduleEchecs.apk. Première fois : longue ; ensuite : rapide.
set -euo pipefail
cd "$(dirname "$0")"

OUTILS="$HOME/.local/share/pendule-echecs"
export JAVA_HOME="$HOME/.local/jdk-17"
source .venv/bin/activate
export PATH="$PATH:$JAVA_HOME/bin:$OUTILS/pkgconfig/bin:$OUTILS/outils/bin"
# OpenSSL et libffi pour le Python de l'ordinateur, jamais pour celui d'Android.
export PKG_CONFIG_PATH="$OUTILS/pkgconfig/ordinateur"

rm -f "$OUTILS"/bin/*.apk
buildozer android debug
cp "$OUTILS"/bin/*.apk PenduleEchecs.apk
ls -lh PenduleEchecs.apk
