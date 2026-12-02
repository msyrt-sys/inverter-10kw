#!/bin/bash
# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
# Kullanım: ./medya_yolu_degistir.sh "https://siteniz.com/blog/wp-content/uploads/2026/12/"
# yazi-tr.html ve yazi-en.html içindeki varsayılan medya yolunu verilen adresle değiştirir.
set -e
[ -z "$1" ] && { echo "Kullanım: $0 <yeni-medya-adresi/>"; exit 1; }
NEW="${1%/}/"
cd "$(dirname "$0")"
for f in yazi-tr.html yazi-en.html; do
  sed -i "s#/wp-content/uploads/inverter10k/#${NEW}#g" "$f"
done
echo "Medya yolu -> ${NEW}"
