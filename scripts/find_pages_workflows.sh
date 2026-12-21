#!/usr/bin/env bash
OWNER="kreier"
echo "repo,build_type,source_branch_or_path,pages_workflows"

# Fetch all public repos that have GitHub Pages enabled via REST API
gh api --paginate "users/$OWNER/repos?per_page=100" \
  --jq '.[] | select(.has_pages == true) | .name' | sort | while read -r repo; do

  # 1. Check Pages build_type ("workflow" or "legacy")
  pages_info=$(gh api "repos/$OWNER/$repo/pages" \
    --jq '[.build_type, (.source.branch // ""), (.source.path // "")] | @tsv' 2>/dev/null)

  IFS=$'\t' read -r build_type branch path <<< "$pages_info"
  source_info="${branch}${path:+:$path}"

  # 2. List workflow files in .github/workflows/
  wf_files=$(gh api "repos/$OWNER/$repo/contents/.github/workflows" \
    --jq '.[].name' 2>/dev/null | grep -E '\.(yml|yaml)$')

  matched=()
  for wf in $wf_files; do
    # Download raw workflow content and check for Pages deployment actions
    content=$(gh api "repos/$OWNER/$repo/contents/.github/workflows/$wf" \
      -H "Accept: application/vnd.github.raw" 2>/dev/null)

    if echo "$content" | grep -qE 'actions/deploy-pages|upload-pages-artifact|peaceiris/actions-gh-pages|github-pages-deploy-action|gh-pages'; then
      matched+=("$wf")
    fi
  done

  wf_list=$(IFS=';'; echo "${matched[*]}")
  echo "$repo,${build_type:-unknown},${source_info},${wf_list:-none}"
done
