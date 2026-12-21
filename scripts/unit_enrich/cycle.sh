#!/bin/bash
# cycle.sh <dir> <pass dir> <db>: plan again from the empty one, then the state after it (sim.json)
set -e; cd "$(dirname "$0")"; python3 norm.py $1 x | head -1; [ -f $2/plan0.json ] || cp $2/plan_$3.json $2/plan0.json; cp $2/plan0.json $2/plan_$3.json; python3 complete.py $1 $2 $3 | cut -c1-2500; python3 simulate.py $2 $3 $2/sim.json
