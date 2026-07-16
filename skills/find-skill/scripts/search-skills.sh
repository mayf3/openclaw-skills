#!/usr/bin/env bash
# search-skills.sh — Multi-source skill search (v2)
# Usage:
#   ./search-skills.sh <query>                    # Single query, all sources
#   ./search-skills.sh --multi "q1|q2"            # Multiple queries
#   ./search-skills.sh --github <query>           # GitHub-only search
#   ./search-skills.sh --quick <query>            # ClawHub + skills.sh only
#
# Sources: ClawHub CN + skills.sh + GitHub web (via smart-search DDGS)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SMART_SEARCH_SCRIPT="$SCRIPT_DIR/../../smart-search/scripts/ddgs_search.py"

usage() {
  echo "Usage: $0 [options] <query>"
  echo "Options:"
  echo "  --multi \"q1|q2|q3\"   Run multiple queries"
  echo "  --github <query>     GitHub-only search"
  echo "  --quick <query>      ClawHub + skills.sh only"
  echo "  --help               Show this help"
  exit 1
}

MODE="all"
QUERY=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --multi) MODE="multi"; QUERY="$2"; shift 2 ;;
    --github) MODE="github"; QUERY="$2"; shift 2 ;;
    --quick) MODE="quick"; QUERY="$2"; shift 2 ;;
    --help) usage ;;
    *) QUERY="$*"; break ;;
  esac
done

[ -z "$QUERY" ] && usage

# ── Source 1: ClawHub ──
search_clawhub() {
  local q="$1"
  if command -v clawhub &>/dev/null; then
    timeout 25 clawhub search "$q" --registry https://cn.clawhub-mirror.com 2>/dev/null || true
  fi
}

# ── Source 2: skills.sh ──
search_skills_sh() {
  local q="$1"
  npx --yes skills find "$q" 2>/dev/null || true
}

# ── Source 3: GitHub web search ──
search_github() {
  local q="$1"
  if [ -f "$SMART_SEARCH_SCRIPT" ]; then
    python3.12 "$SMART_SEARCH_SCRIPT" \
      -q "site:github.com $q" \
      --lang en \
      --fallback \
      -m 8 \
      --timeout 20 \
      --urls-only 2>/dev/null || true
  fi
}

# ── Single query ──
search_single() {
  local q="$1"
  case "$MODE" in
    github)
      echo "--- GitHub: $q ---"
      search_github "$q"
      ;;
    quick)
      echo "--- ClawHub: $q ---"
      search_clawhub "$q"
      echo ""
      echo "--- skills.sh: $q ---"
      search_skills_sh "$q"
      ;;
    all)
      echo "--- ClawHub: $q ---"
      search_clawhub "$q"
      echo ""
      echo "--- skills.sh: $q ---"
      search_skills_sh "$q"
      echo ""
      echo "--- GitHub: $q ---"
      search_github "$q"
      ;;
  esac
}

# ── Main ──
if [ "$MODE" = "multi" ]; then
  IFS='|' read -ra QUERIES <<< "$QUERY"
  for q in "${QUERIES[@]}"; do
    q=$(echo "$q" | xargs)
    [ -n "$q" ] && search_single "$q" && echo ""
  done
else
  search_single "$QUERY"
fi

echo ""
echo "💡 Next: inspect-github-skill.sh <repo-url> to check skill quality."
