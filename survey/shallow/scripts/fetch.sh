#!/bin/bash
# usage: fetch.sh name url
d=/home/user/research-work/survey-shallow/data
curl -sL -m 60 -A "research-client/0.1" -o "$d/$1.raw" "$2"; echo "$(stat -c %s $d/$1.raw) $1 $2" >> $d/INDEX
python3 -I /home/user/research-work/survey-shallow/scripts/h2t.py "$d/$1.raw" > "$d/$1.txt"
