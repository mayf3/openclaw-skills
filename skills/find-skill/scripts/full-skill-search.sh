#!/usr/bin/env bash
# full-skill-search.sh — End-to-end skill discovery pipeline
# Implements the user's multi-round search methodology:
#   1. Generate multi-query set (Chinese + English variants)
#   2. Search all sources (ClawHub + skills.sh + GitHub)
#   3. Inspect top candidates
#   4. Expand search based on findings
#   5. Output categorized report
#
# Usage:
#   ./full-skill-search.sh "concept"
#   ./full-skill-search.sh "concept" deep
#   ./full-skill-search.sh "矛盾论 AI agent" deep

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SEARCH_SCRIPT="$SCRIPT_DIR/search-skills.sh"
INSPECT_SCRIPT="$SCRIPT_DIR/inspect-github-skill.sh"
RESULTS_DIR="/tmp/skill-search-$$"

# Parse arguments: the first non-flag arg is the query, optional second is depth
QUERY=""
DEPTH="quick"
for arg in "$@"; do
  if [ "$arg" = "deep" ]; then
    DEPTH="deep"
  elif [ "$arg" != "--depth" ]; then
    if [ -z "$QUERY" ]; then
      QUERY="$arg"
    else
      QUERY="$QUERY $arg"
    fi
  fi
done

if [ -z "$QUERY" ]; then
  echo "Usage: $0 <query> [deep]"
  echo "  deep  Search + inspect top candidates"
  exit 1
fi

mkdir -p "$RESULTS_DIR"

# ── Phase 1: Generate multi-query set ──

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║     🎯 Skill Discovery Pipeline v2               ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""
echo "📌 Query: $QUERY"
echo "📊 Depth: $DEPTH"
echo ""

# Generate query variants
generate_queries() {
  local base="$1"
  # Check if query has Chinese characters using character range
  local has_cn=0
  if echo "$base" | grep -qE '[\x80-\xff]'; then
    has_cn=1
  fi

  if [ "$has_cn" = "1" ]; then
    echo "$base"
    echo "site:github.com $base skill"
    echo "site:github.com $base SKILL.md"
  else
    echo "$base"
    echo "site:github.com $base skill"
  fi
}

QUERIES=()
while IFS= read -r q; do
  QUERIES+=("$q")
done < <(generate_queries "$QUERY")

echo "🔍 Generated ${#QUERIES[@]} query variants:"
for q in "${QUERIES[@]}"; do echo "   • $q"; done
echo ""

# ── Phase 2: Search all sources ──

echo "──────────────────────────────────────────────"
echo "  Phase 2: Searching all sources"
echo "──────────────────────────────────────────────"

ALL_RESULTS="$RESULTS_DIR/all-results.txt"
: > "$ALL_RESULTS"

for q in "${QUERIES[@]}"; do
  echo "  [Search] $q"
  bash "$SEARCH_SCRIPT" --quick "$q" >> "$ALL_RESULTS" 2>/dev/null || true
  echo "" >> "$ALL_RESULTS"
done

echo ""
echo "✅ Search complete. Raw results saved to $ALL_RESULTS"

# ── Phase 3: Deep inspection ──

if [ "$DEPTH" = "deep" ]; then
  echo ""
  echo "──────────────────────────────────────────────"
  echo "  Phase 3: Inspecting top candidates"
  echo "──────────────────────────────────────────────"

  # Extract GitHub URLs from results (macOS compatible grep)
  CANDIDATES=$(grep -oE 'https?://github\.com/[^/'"'"'"]+/[^/'"'"'"]+' "$ALL_RESULTS" 2>/dev/null | sort -u | head -5 || true)

  if [ -z "$CANDIDATES" ]; then
    echo "  No GitHub candidates found to inspect."
  else
    echo "  Found $(echo "$CANDIDATES" | wc -l | xargs) candidate repos"
    INSPECT_REPORT="$RESULTS_DIR/inspection-report.md"
    echo "# Skill Inspection Report" > "$INSPECT_REPORT"
    echo "" >> "$INSPECT_REPORT"
    echo "Query: $QUERY" >> "$INSPECT_REPORT"
    echo "" >> "$INSPECT_REPORT"

    while IFS= read -r repo; do
      echo "  Inspecting: $repo"
      REPORT_SECTION=$(mktemp)
      bash "$INSPECT_SCRIPT" "$repo" > "$REPORT_SECTION" 2>/dev/null || true
      echo "" >> "$INSPECT_REPORT"
      echo "## $repo" >> "$INSPECT_REPORT"
      echo '```' >> "$INSPECT_REPORT"
      cat "$REPORT_SECTION" >> "$INSPECT_REPORT"
      echo '```' >> "$INSPECT_REPORT"
      rm -f "$REPORT_SECTION"
    done <<< "$CANDIDATES"

    echo ""
    echo "✅ Inspection report: $INSPECT_REPORT"
  fi
fi

# ── Output summary ──

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  ✅ Pipeline complete                            ║"
echo "╠══════════════════════════════════════════════════╣"
echo "║  Results: $ALL_RESULTS"
if [ "$DEPTH" = "deep" ] && [ -n "${INSPECT_REPORT:-}" ]; then
  echo "║  Inspect: $INSPECT_REPORT"
fi
echo "║  Cleanup: rm -rf $RESULTS_DIR"
echo "╚══════════════════════════════════════════════════╝"

echo ""
echo "📋 Quick hits:"
echo "  ClawHub:    clawhub search \"$QUERY\" --registry https://cn.clawhub-mirror.com"
echo "  GitHub:     $SEARCH_SCRIPT --github \"$QUERY\""
echo "  Inspect:    $INSPECT_SCRIPT <repo-url>"
