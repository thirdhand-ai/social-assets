#!/bin/bash
# usage: sheet.sh video out.png t1 t2 ...
v=$1; o=$2; shift 2; d=$(mktemp -d); i=0
for t in "$@"; do ffmpeg -v error -y -ss $t -i $v -frames:v 1 -vf scale=270:480 $d/f_$(printf %02d $i).png; i=$((i+1)); done
python3 -c "
from PIL import Image;import glob
fs=sorted(glob.glob('$d/f_*.png'));s=Image.new('RGB',(270*len(fs),480))
[s.paste(Image.open(f),(i*270,0)) for i,f in enumerate(fs)];s.save('$o')"
