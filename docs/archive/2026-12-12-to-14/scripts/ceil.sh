cd "<repo>"
common="--configs nvfp4:max --merge --reasoning none --no-prefill --prefill-runs 3 --longctx 524288 --out docs/benchmarks/2026-12-14-longctx"
for i in 1 2; do
  echo "##### @cl1m-$i $(date +%H:%M:%S)"
  python -u scripts/matrix.py $common --tag @cl1m-$i --engine-args="--conversation-cache-min-free-mib 8192 --decode-timing --wait-stats"
  echo "exit $?"
  echo "##### @cl576-$i $(date +%H:%M:%S)"
  python -u scripts/matrix.py $common --tag @cl576-$i --engine-args="--max-context 589824 --conversation-cache-min-free-mib 8192 --decode-timing --wait-stats"
  echo "exit $?"
done
