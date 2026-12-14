#!/bin/bash
# Tests ci/state.sh against throwaway local repositories. Usage: bash ci/test_state.sh [path to state.sh]
SH=$(cd "$(dirname "$0")" && pwd)/state.sh; [ -n "$1" ] && SH=$1; T=$(mktemp -d); export STATE_RETRY_WAIT=0; R=$T/remote.git; git init -q --bare "$R"; F=0
run() { RUNNER_TEMP=$T/$1; export RUNNER_TEMP; mkdir -p "$RUNNER_TEMP"; shift; STATE_URL=${U:-$R} bash "$SH" "$@" >"$T/out" 2>&1; }
ok() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: got '$2', want '$3'"; sed 's/^/     /' "$T/out"; F=1; fi; }
show() { git --git-dir="$R" show "state-x:$1" 2>/dev/null; }
run a restore x $T/d1; ok "first run with no branch" $? 0; echo one > $T/d1/f; run a save x $T/d1; ok "first save" $?/$(show f) 0/one
run b restore x $T/d2; ok "restore" $?/$(cat $T/d2/f) 0/one; echo two > $T/d2/f; mkdir $T/d2/sub; echo s > $T/d2/sub/g; run b save x $T/d2; ok "save replaces" $?/$(show f)/$(show sub/g) 0/two/s
echo three > $T/d2/f; run b save x $T/d2; ok "second save in one job" $?/$(show f) 0/three
run c restore x $T/d3; rm $T/d3/sub/g; run c save x $T/d3; ok "deleted file is removed" $?/$(show sub/g) 0/
U=$T/missing.git run d restore x $T/d4; ok "unreachable remote fails restore" $? 1; echo bad > $T/d4/f; run d save x $T/d4; ok "save refused after failed restore" $?/$(show f) 1/three
run e restore x $T/d5; run h restore x $T/d6; echo other > $T/d6/f; run h save x $T/d6; echo mine > $T/d5/f; run e save x $T/d5; ok "concurrent change is not overwritten" $?/$(show f) 1/other
run i restore x $T/d7; echo lost > $T/d7/f; U=$T/missing.git; git --git-dir=$T/i/state-x.git remote set-url origin $T/missing.git; run i save x $T/d7; ok "push failure is reported" $?/$(show f) 1/other; U=
run j restore x $T/d8; run j save x $T/d8; ok "save with no changes" $?/$(show f) 0/other
run k restore y $T/d9; run k save y $T/d9; ok "empty new job" $? 0
run l restore x $T/d10; echo blocked > $T/d10/f; mkdir -p $T/l/state-x.git/refs/heads; for n in main master; do : > $T/l/state-x.git/refs/heads/$n.lock; done; run l save x $T/d10; ok "failed commit is reported" $?/$(show f) 1/other
rm -rf "$T"; [ $F = 0 ] && echo "ALL PASS" || { echo "FAILED"; exit 1; }
