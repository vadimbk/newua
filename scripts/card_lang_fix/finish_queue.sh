#!/bin/bash
# Wait for the running run_queue.sh, then send files added after it started.
cd "$(dirname "$0")"
while pgrep -fx '/bin/bash ./run_queue.sh' > /dev/null; do sleep 5; done
./run_queue.sh >> tr/queue.log 2>&1; tail -70 tr/queue.log
