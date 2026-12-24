#!/bin/sh
# every final picture, one process at a time, resumable (existing files are kept)
cd "$(dirname "$0")"; export PYTHONUTF8=1; PY=../../.venv/Scripts/python; L=../raw/final.log
run() { echo "== $*" >>$L; $PY "$@" >>$L 2>&1; }
run film.py land 240 1600 900 40 film_land
run cfg_render.py land
run loop_render.py land
run back_render.py land 240
run hero_render.py land
run hero_render.py port
run back_render.py port 160
run cfg_render.py port
run film.py port 160 832 1664 40 film_port
run loop_render.py port
echo ALLDONE >>$L
