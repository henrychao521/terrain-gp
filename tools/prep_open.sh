#!/bin/bash
# What lies and stands on the streets, from the open data of the city: data/ground.*, data/furniture.json, data/parking.json. To be run again whenever the streets (data/taipei_osm.json) change:
# the parking rows name a street by its number there, the drain covers and lamps are left out where no street of the game is.
#   bash tools/prep_open.sh <folder of extracts (tools/cut_opendata.py)> <parking spaces, zip> [data folder before, to compare with tools/test/open_check.py] [parking spaces of New Taipei, csv]
# PY: a python with pyshp and shapely (default python3). About 10 s.
set -e
E=$(cd "$1" && pwd); Z=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); B=${3:+$(cd "$3" && pwd)}; N=${4:+$(cd "$(dirname "$4")" && pwd)/$(basename "$4")}; cd "$(dirname "$0")/.."; PY=${PY:-python3}
"$PY" -I tools/prep_ground.py "$E"; "$PY" -I tools/prep_furniture.py "$E"; "$PY" -I tools/prep_parking.py "$Z" ${N:+"$N"}
"$PY" -I tools/test/open_check.py "${B:-data}" data
