#!/usr/bin/env bash
set -euo pipefail

OWNER="kreier"
OUT_DIR="data"
REPO_CSV="$OUT_DIR/pages_workflows.csv"
STATS_CSV="$OUT_DIR/statistics.csv"

mkdir -p "$OUT_DIR"

echo "repo,created_at,commits,has_pages,build_type,source_branch_or_path,pages_workflows" > "$REPO_CSV"

# Counters for statistics.csv
total_repos=0
public_repos=0
private_repos=0
pages_enabled=0
pages_workflow_mode=0
pages_legacy_mode=0
pages_with_multiple_wf=0
total_commits=0

# Fetch all owned repos (public + private) so private ones can be counted safely
# Output TSV: name, private(true/false), created_at, has_pages, default_branch
gh api --paginate "user/repos?affiliation=owner&per_page=100" \
  --jq '.[] | [.name, .private, .created_at, .has_pages, (.default_branch // "main")] | @tsv' \
  | sort > /tmp/all_repos.tsv

while IFS=$'\t' read -r repo is_private created_at has_pages default_branch; do
  total_repos=$((total_repos + 1))

  # Count private repos but NEVER write their names/details to the public CSV
  if [[ "$is_private" == "true" ]]; then
    private_repos=$((private_repos + 1))
    continue
  fi

  public_repos=$((public_repos + 1))

  # Get commit count via REST pagination header (fast, avoids cloning 200+ repos)
  # Requests 1 commit per page; the "last" page number in the Link header equals total commits
  commits=$(gh api -i "repos/$OWNER/$repo/commits?sha=$default_branch&per_page=1" 2>/dev/null \
    | grep -i '^link:' \
    | sed -n 's/.*page=\([0-9]*\)>; rel="last".*/\1/p' || true)

  if [[ -z "$commits" ]]; then
    # Fallback for empty repos or repos with exactly 1 commit (no Link header)
    has_one=$(gh api "repos/$OWNER/$repo/commits?sha=$default_branch&per_page=1" \
      --jq 'length' 2>/dev/null || echo "0")
    commits="${has_one:-0}"
  fi
  total_commits=$((total_commits + commits))

  build_type=""
  source_info=""
  wf_list=""

  if [[ "$has_pages" == "true" ]]; then
    pages_enabled=$((pages_enabled + 1))

    # 1. Check Pages build_type ("workflow" or "legacy")
    pages_info=$(gh api "repos/$OWNER/$repo/pages" \
      --jq '[.build_type, (.source.branch // ""), (.source.path // "")] | @tsv' 2>/dev/null || true)

    IFS=$'\t' read -r build_type branch path <<< "$pages_info"
    source_info="${branch}${path:+:$path}"

    [[ "$build_type" == "workflow" ]] && pages_workflow_mode=$((pages_workflow_mode + 1))
    [[ "$build_type" == "legacy" ]] && pages_legacy_mode=$((pages_legacy_mode + 1))

    # 2. List workflow files in .github/workflows/
    wf_files=$(gh api "repos/$OWNER/$repo/contents/.github/workflows" \
      --jq '.[].name' 2>/dev/null | grep -E '\.(yml|yaml)$' || true)

    matched=()
    for wf in $wf_files; do
      content=$(gh api "repos/$OWNER/$repo/contents/.github/workflows/$wf" \
        -H "Accept: application/vnd.github.raw" 2>/dev/null || true)

      if echo "$content" | grep -qE 'actions/deploy-pages|upload-pages-artifact|peaceiris/actions-gh-pages|github-pages-deploy-action|gh-pages'; then
        matched+=("$wf")
      fi
    done

    if [[ ${#matched[@]} -gt 1 ]]; then
      pages_with_multiple_wf=$((pages_with_multiple_wf + 1))
    fi
    wf_list=$(IFS=';'; echo "${matched[*]}")
  fi

  echo "$repo,$created_at,$commits,$has_pages,${build_type:-none},${source_info},${wf_list:-none}" >> "$REPO_CSV"
done < /tmp/all_repos.tsv

rm -f /tmp/all_repos.tsv

# Export summary statistics
cat <<EOF > "$STATS_CSV"
metric,value
generated_at,$(date -u +%Y-%m-%dT%H:%M:%SZ)
total_repositories,$total_repos
public_repositories,$public_repos
private_repositories,$private_repos
pages_enabled,$pages_enabled
pages_workflow_mode,$pages_workflow_mode
pages_legacy_mode,$pages_legacy_mode
pages_multiple_workflows,$pages_with_multiple_wf
total_public_commits,$total_commits
EOF

echo "Done."
echo "--- Summary ($STATS_CSV) ---"
cat "$STATS_CSV"
