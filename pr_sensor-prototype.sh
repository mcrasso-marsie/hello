#!/usr/bin/env bash
# Prototype (#227): a GitHub PR sensor for Synthesis, outside Synthesis.
#
# One pass over one project. It reads the open landing PRs (head feature/SPEC-*)
# with gh, and sends to Synthesis, with the synthesis CLI:
#   - pr_comment:  one signal for each open review thread, from its first comment,
#   - trunk_moved: one signal for each landing PR whose branch does not contain
#                  the trunk head; from = the merge base, to = the trunk head.
# An event that `synthesis signals list` already has is not sent again: the same
# comment_id, or the same pr and to.
#
# Usage:  SYNTHESIS_SENSOR_ID=<id from `synthesis signals sensors add`> ./pr_sensor-prototype.sh [--root <project>]
# Needs:  gh (logged in), jq, synthesis.
set -euo pipefail

root="."
if [[ "${1:-}" == "--root" ]]; then root="$2"; fi
: "${SYNTHESIS_SENSOR_ID:?set SYNTHESIS_SENSOR_ID to the id that 'synthesis signals sensors add' gives}"
cd "$root" # gh finds the GitHub repo from the git remote of the project.

repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
query='query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    pullRequests(states: OPEN, first: 50) { nodes {
      number headRefName baseRefName
      reviewThreads(first: 100) { nodes {
        id isResolved
        comments(first: 1) { nodes { databaseId body author { login } } }
      } }
    } }
  }
}'
landing_prs=$(gh api graphql -f query="$query" -F owner="${repo%/*}" -F name="${repo#*/}" \
  --jq '[.data.repository.pullRequests.nodes[] | select(.headRefName | startswith("feature/SPEC-"))]')
known=$(synthesis signals list)
errors=$(mktemp)
trap 'rm -f "$errors"' EXIT

submit() { # kind, data
  local event output
  event=$(jq -nc --arg sensor "$SYNTHESIS_SENSOR_ID" --arg kind "$1" --argjson data "$2" '{sensor_id: $sensor, kind: $kind, data: $data}')
  if output=$(synthesis signals submit --event "$event" 2>"$errors"); then
    echo "sent    $1 $(jq -r .id <<<"$output")"
  else
    echo "failed  $1: $(tail -1 "$errors")" >&2
  fi
}

jq -c '.[] | . as $pr | .reviewThreads.nodes[] | select(.isResolved | not) | .id as $thread | .comments.nodes[0]
  | {branch: $pr.headRefName, pr: $pr.number, comment_id: .databaseId, thread_id: $thread, body: .body, author: (.author.login // "ghost")}' \
  <<<"$landing_prs" | while read -r data; do
  comment_id=$(jq .comment_id <<<"$data")
  if jq -e --argjson id "$comment_id" 'any(.signals[]; .kind == "pr_comment" and .data.comment_id == $id)' <<<"$known" >/dev/null; then
    echo "skipped pr_comment $comment_id: already sent"
  else
    submit pr_comment "$data"
  fi
done

jq -c '.[] | {pr: .number, branch: .headRefName, trunk: .baseRefName}' <<<"$landing_prs" | while read -r pr; do
  read -r number branch trunk < <(jq -r '"\(.pr) \(.branch) \(.trunk)"' <<<"$pr")
  compare=$(gh api "repos/$repo/compare/$trunk...$branch" --jq '{behind: .behind_by, from: .merge_base_commit.sha, to: .base_commit.sha}')
  if [[ $(jq .behind <<<"$compare") == 0 ]]; then
    echo "skipped trunk_moved $number: $branch contains $trunk"
    continue
  fi
  to=$(jq -r .to <<<"$compare")
  if jq -e --argjson pr "$number" --arg to "$to" 'any(.signals[]; .kind == "trunk_moved" and .data.pr == $pr and .data.to == $to)' <<<"$known" >/dev/null; then
    echo "skipped trunk_moved $number: already sent for $to"
  else
    submit trunk_moved "$(jq -c --argjson c "$compare" '. + {from: $c.from, to: $c.to}' <<<"$pr")"
  fi
done
