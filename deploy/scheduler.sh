#!/bin/sh
# Runs the scraper, waits, and repeats. The container's entrypoint.
#   SCRAPE_INTERVAL_SECONDS  seconds between the end of one run and the start of the next (default 10800 = 3 h)
#   SCRAPE_COMMAND           what to run (default: python main.py)
INTERVAL="${SCRAPE_INTERVAL_SECONDS:-10800}"
COMMAND="${SCRAPE_COMMAND:-python main.py}"

trap 'echo "stopping"; exit 0' TERM INT

while true; do
  echo "=== scrape started $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
  sh -c "$COMMAND"
  code=$?
  # Exit code 2 means some source failed (see the table above this line); 0 means all sources were fine.
  echo "=== scrape finished with exit code $code at $(date -u '+%Y-%m-%d %H:%M:%S UTC'); next run in ${INTERVAL}s"
  sleep "$INTERVAL" &
  wait $!
done
