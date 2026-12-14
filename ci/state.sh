#!/bin/bash
# Usage: ci/state.sh restore|save NAME DIR
# Each job keeps its data on an orphan branch state-NAME. Restore copies it into DIR; save replaces the branch with DIR as
# one new commit (git only uploads files that changed, so pushes stay small).
# Safety (2026-12-13): a failed download is an error, not "no data yet". Save refuses to run unless restore succeeded in this
# job, only replaces the exact commit that was restored, and fails loudly if the push did not land.
set -e
ACT=$1; NAME=$2; mkdir -p "$3"; DIR=$(cd "$3" && pwd)
URL="${STATE_URL:-https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git}"; S="$RUNNER_TEMP/state-$NAME.git"; MARK="$RUNNER_TEMP/state-$NAME.base"
REF="refs/heads/state-$NAME"; WAIT=${STATE_RETRY_WAIT:-5}
g() { git --git-dir="$S" --work-tree="$DIR" -C "$DIR" "$@"; }
die() { echo "::error::state-$NAME: $1"; exit 1; }
remote_head() {   # prints the branch's commit, or "none" if the branch does not exist; fails if GitHub cannot be read
  local out rc i
  for i in 1 2 3 4; do
    rc=0; out=$(git ls-remote --exit-code "$URL" "$REF" 2>/dev/null) || rc=$?
    if [ $rc = 0 ]; then echo "${out%%[[:space:]]*}"; return 0; fi
    if [ $rc = 2 ]; then echo none; return 0; fi
    sleep "$WAIT"
  done
  return 1
}
if [ ! -d "$S" ]; then git init -q --bare "$S"; git --git-dir="$S" remote add origin "$URL"; fi
if [ "$ACT" = restore ]; then
  rm -f "$MARK"; HEAD_SHA=$(remote_head) || die "could not reach the saved data; stopping so it is not overwritten"
  if [ "$HEAD_SHA" = none ]; then echo none > "$MARK"; echo "no state-$NAME yet"; exit 0; fi
  ok=0; for i in 1 2 3 4; do git --git-dir="$S" fetch -q --depth 1 origin "$REF" 2>/dev/null && { ok=1; break; }; sleep "$WAIT"; done
  [ $ok = 1 ] || die "download failed; stopping so the saved data is not overwritten"
  g checkout -q FETCH_HEAD -- . || die "could not unpack the saved data"
  git --git-dir="$S" rev-parse FETCH_HEAD > "$MARK"; echo "restored state-$NAME"
elif [ "$ACT" = save ]; then
  [ -s "$MARK" ] || die "not restored in this job; refusing to overwrite the saved data"
  BASE=$(cat "$MARK"); [ "$BASE" = none ] && LEASE="" || LEASE=$BASE
  g add -A .
  TREE=$(git --git-dir="$S" write-tree) || die "could not pack this run's data; it was NOT stored"
  OLD=$(git --git-dir="$S" rev-parse -q --verify "HEAD^{tree}" || true)
  if [ -z "$OLD" ] && [ "$BASE" = none ] && [ -z "$(git --git-dir="$S" ls-files | head -1)" ]; then echo "nothing to save for state-$NAME"; exit 0; fi
  if [ "$TREE" != "$OLD" ]; then
    g -c user.name="paper-bot" -c user.email="paper-bot@users.noreply.github.com" commit -q --allow-empty -m "state $(date -u +%FT%TZ)" || die "commit failed; this run's data was NOT stored"
  fi
  NEW=$(git --git-dir="$S" rev-parse -q --verify HEAD) || die "commit failed; this run's data was NOT stored"
  for i in 1 2 3 4; do
    git --git-dir="$S" push -q --force-with-lease="$REF:$LEASE" origin "HEAD:$REF" 2>/dev/null || true
    NOW=$(remote_head) || NOW=unknown
    if [ "$NOW" = "$NEW" ]; then echo "$NEW" > "$MARK"; echo "saved state-$NAME"; exit 0; fi
    if [ "$NOW" != unknown ] && [ "$NOW" != "$BASE" ]; then die "the branch changed while this job ran; not overwriting it"; fi
    sleep "$WAIT"
  done
  die "save failed after 4 tries; this run's data was NOT stored"
else die "unknown action $ACT"; fi
