#!/usr/bin/env bash
# Trigger a Redroid Phone APK test on GitHub Actions.
#
# Usage:
#   ./trigger.sh <apk_url> [wait_seconds]
#
# Requires: gh CLI authenticated (gh auth login) with a token that has the
#   `repo` and `workflow` scopes, or a GH_TOKEN env var with the same scopes.
# The workflow runs on the public repo dimaz26/redroid-phone.
set -euo pipefail

REPO="${REPO:-dimaz26/redroid-phone}"
WORKFLOW="redroid-phone.yml"

APK_URL="${1:-}"
WAIT="${2:-20}"

if [ -z "$APK_URL" ]; then
  echo "usage: $0 <apk_url> [wait_seconds]" >&2
  exit 2
fi

gh api -X POST "repos/$REPO/actions/workflows/$WORKFLOW/dispatches" \
  -f ref=main \
  -f "inputs[apk_url]=$APK_URL" \
  -f "inputs[wait_seconds]=$WAIT"

echo "Dispatched $WORKFLOW on $REPO for:"
echo "  $APK_URL (wait ${WAIT}s)"
echo "Watch it with:"
echo "  gh run list --repo $REPO --workflow $WORKFLOW"
