#!/bin/sh
# usage: sh run.sh  -> re-render key frames + sheets for every reel
for n in $(seq 4 31); do node shot.js r$n > /tmp/r$n.log 2>&1 && python3 sheet.py r$n >> /tmp/r$n.log 2>&1 || { echo FAIL $n; tail -5 /tmp/r$n.log; }; done; echo done
