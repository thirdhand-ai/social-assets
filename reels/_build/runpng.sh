#!/bin/sh
for n in $(seq 4 31); do PNG=1 node shot.js r$n > /tmp/p$n.log 2>&1 || { echo FAIL $n; tail -3 /tmp/p$n.log; }; done; echo done
