#!/bin/sh
# ana.sh TAG: waits (capped at 20 min) for SP/m6d1/TAG/TAG_DONE, then judges the run into SP/m6d1/TAG_*.txt: checkframe
# on every dump (cfrun), an2, late, beam, costfit, pace, ww5 (the write watch by window), sprlines, the cages' lag
# (cglag6) and boss6sim with the port's hits (b6hits), and a count of dumps against verdicts.
SP=/private/tmp/claude-501/-Users-rodrigogarcia-Library-Mobile-Documents-com-apple-CloudDocs-Projects-VSCode-Projects-msxports/7b14b162-83e2-4077-bca6-1d4010268986/scratchpad
T=$1; O=$SP/m6d1; D=$O/$T; R=$SP/rca-m6a5; LB=$O/r/game_m6c.labels; VP=$HOME/.venvs/msxports/bin/python
M6A6="/Users/rodrigogarcia/Library/Mobile Documents/com~apple~CloudDocs/Projects/VSCode Projects/msxports/robocop-arcade/build/m6a6/scripts"
for i in $(seq 1 600); do [ -f $D/${T}_DONE ] && break; sleep 2; done
[ -f $D/${T}_DONE ] || { echo TIMEOUT > $O/${T}_ana.done; exit 4; }
sleep 3
timeout 3000 $VP $R/tools/m6c2d/cfrun.py $D $T $LB $SP/m6a5/bt/conv > $O/${T}_cfrun.txt 2>&1
python3 $R/tools/m6c2c/an2.py $D $T > $O/${T}_an2.txt 2>&1
python3 $R/tools/m6c2d/late.py $D $T $LB > $O/${T}_late.txt 2>&1
python3 $R/tools/m6c3/beam.py $D $T > $O/${T}_beam.txt 2>&1
python3 $SP/m6c3c/costfit.py $D/${T}_beam.txt > $O/${T}_cost.txt 2>&1
(cd $O && $VP $SP/m6c3b/pace3.py $R/tools/m6c2d $LB $T > $O/${T}_pace.txt 2>&1)
TC=$(grep " clear: " $D/${T}_c1.txt | head -1 | cut -d' ' -f1); TF=$(grep " fg_next: " $D/${T}_c1.txt | head -1 | cut -d' ' -f1)
python3 $R/tools/m6c5/ww5.py $D $T ${TC:-99999} ${TF:-99999} > $O/${T}_ww5.txt 2>&1
timeout 1800 $VP $R/tools/gate/sprlines.py --labels $LB $D/${T}_d*.vram > $O/${T}_spr.txt 2>&1 || timeout 1800 $VP $R/tools/gate/sprlines.py --labels $O/r/game_m6c $D/${T}_d*.vram > $O/${T}_spr2.txt 2>&1
python3 "$M6A6/cglag6.py" $D/$T > $O/${T}_lag.txt 2>&1
python3 $R/tools/m6d1/b6hits.py $D/${T}_t.txt > $O/${T}_hits.txt 2>&1
grep -h -E "rl [0-9]" $D/${T}_rl.txt > $O/${T}_rl.txt 2>&1
{ cat $D/${T}_DONE; echo "clear $TC fg_next $TF"; echo "ramd $(ls $D | grep -c "_d[0-9]*\.ramd$") cf $(ls $D | grep -c "_d[0-9]*\.cf$") exact $(grep -l "): exact$" $D/*.cf | wc -l) notgrade $(grep -l "NOT grade" $D/*.cf | wc -l) timeout $(grep -l TIMEOUT $D/*.cf | wc -l)"; grep -L "): exact$" $D/*.cf | sed 's#.*/##' | tr '\n' ' '; echo; } > $O/${T}_count.txt
echo done > $O/${T}_ana.done
