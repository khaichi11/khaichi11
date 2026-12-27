#!/bin/bash
# Merender gambar kartu dengan Blender 5.2, lalu menyimpannya sebagai WebP di assets/art.
#
#   ./render.sh               semua gambar
#   ./render.sh desk plants   hanya yang disebut
#
# Perlu python3 dengan Pillow. Kalau blender tidak ada di PATH:
#
#   BLENDER=/letak/blender ./render.sh
set -e
cd "$(dirname "$0")"
hasil=$(mktemp -d)
trap 'rm -rf "$hasil"' EXIT

render() {   # benda, berkas, piksel per satuan
  "${BLENDER:-blender}" -b -P studio.py -- "$1" "$hasil/$2.png" "$3" 128 | grep -E "Error|SELESAI" || true
}

for g in ${*:-hero hero-narrow desk desk-narrow bowl exam plants pond ruler ruler-narrow wires pencil camera cable}; do
  case $g in
    hero)        render semua hero 122.75 ;;
    hero-narrow) render atas hero-atas 101.55; render bawah hero-bawah 101.55 ;;
    *)           render "adegan:${g//-/_}" "$g" 200 ;;
  esac
done
python3 webp.py "$hasil"
