#!/usr/bin/env bash
# Run every guard and write the green seal, without pushing.
# pray_push.sh then pushes only when the seal matches the tree it is about to push.
set -euo pipefail
export PRAY_NO_PUSH=1
exec "$(dirname "$0")/pray_push.sh"
