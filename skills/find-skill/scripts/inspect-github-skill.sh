#!/usr/bin/env bash
# inspect-github-skill.sh — Inspect a GitHub repo for agent skill quality
# Usage:
#   ./inspect-github-skill.sh <github-repo-url>
#   ./inspect-github-skill.sh <owner/repo>
#
# Checks:
#   1. Has SKILL.md? ✅/❌
#   2. Frontmatter completeness (name, description)
#   3. Has scripts/? Has references/? Has assets/?
#   4. Content quality: specific workflow steps? concrete examples?
#   5. Installability: install instructions? dependency list?
#   6. Safety check: hidden commands? eval/fetch calls?

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

usage() {
  echo "Usage: $0 <github-url-or-owner/repo>"
  echo "Example: $0 https://github.com/openclaw/skills/tree/main/skills/tavily-search"
  echo "         $0 openclaw/skills"
  exit 1
}

[ $# -eq 0 ] && usage

INPUT="$1"

# Normalize URL to owner/repo format
if [[ "$INPUT" =~ ^https?://github\.com/([^/]+)/([^/]+) ]]; then
  OWNER="${BASH_REMATCH[1]}"
  REPO="${BASH_REMATCH[2]%%.git}"
  REPO="${REPO%/}"
elif [[ "$INPUT" =~ ^([^/]+)/([^/]+)$ ]]; then
  OWNER="${BASH_REMATCH[1]}"
  REPO="${BASH_REMATCH[2]%%.git}"
  REPO="${REPO%/}"
else
  echo "❌ Unrecognized format: $INPUT"
  echo "   Use owner/repo or full GitHub URL"
  exit 1
fi

echo "=========================================="
echo "🔍 Inspecting: $OWNER/$REPO"
echo "=========================================="

# ── Check 1: Find SKILL.md ──
SKILL_URL="https://raw.githubusercontent.com/$OWNER/$REPO/main/SKILL.md"
ALT_SKILL_URL="https://raw.githubusercontent.com/$OWNER/$REPO/master/SKILL.md"
SKILL_CONTENT=""

SKILL_CONTENT=$(curl -sfL "$SKILL_URL" 2>/dev/null) || \
SKILL_CONTENT=$(curl -sfL "$ALT_SKILL_URL" 2>/dev/null) || true

if [ -z "$SKILL_CONTENT" ]; then
  echo -e "${RED}❌ SKILL.md: NOT FOUND${NC}"
  echo "   Tried: $SKILL_URL"
  echo "   Tried: $ALT_SKILL_URL"
  echo ""
  echo "🔎 Try checking if skill is in a subdirectory:"
  echo "   https://github.com/$OWNER/$REPO/tree/main/skills/"
  exit 1
fi
echo -e "${GREEN}✅ SKILL.md: FOUND${NC}"

# ── Check 2: Extract YAML frontmatter ──
FRONTMATTER=$(echo "$SKILL_CONTENT" | sed -n '/^---$/,/^---$/p')
SKILL_NAME=$(echo "$FRONTMATTER" | grep -oE '(?<=^name: ).*' | head -1)
SKILL_DESC=$(echo "$FRONTMATTER" | grep -oE '(?<=^description: ).*' | head -1)

echo ""
echo "📋 Frontmatter:"
if [ -n "$SKILL_NAME" ]; then
  echo -e "  ${GREEN}✅ name:${NC} $SKILL_NAME"
else
  echo -e "  ${RED}❌ name: MISSING${NC}"
fi
if [ -n "$SKILL_DESC" ]; then
  DESC_LEN=${#SKILL_DESC}
  echo -e "  ${GREEN}✅ description:${NC} ${SKILL_DESC:0:80}... (${DESC_LEN} chars)"
else
  echo -e "  ${RED}❌ description: MISSING${NC}"
fi

# ── Check 3: Check for scripts/ references/ assets/ ──
echo ""
echo "📂 Bundled Resources:"

# Check scripts by looking for script references in SKILL.md
SCRIPT_REFS=$(echo "$SKILL_CONTENT" | grep -oiP 'scripts/[a-zA-Z0-9_.-]+\.(py|sh|js|ts)' | sort -u | head -10)
if [ -n "$SCRIPT_REFS" ]; then
  echo -e "  ${GREEN}✅ scripts/:${NC} $(echo "$SCRIPT_REFS" | wc -l | xargs) scripts referenced"
  echo "$SCRIPT_REFS" | sed 's/^/       → /'
else
  echo -e "  ${YELLOW}⚠️  scripts/:${NC} none referenced"
fi

REF_REFS=$(echo "$SKILL_CONTENT" | grep -oiP 'references/[a-zA-Z0-9_.-]+\.(md|txt|csv)' | sort -u | head -10)
if [ -n "$REF_REFS" ]; then
  echo -e "  ${GREEN}✅ references/:${NC} $(echo "$REF_REFS" | wc -l | xargs) references"
else
  echo -e "  ${YELLOW}⚠️  references/:${NC} none"
fi

# ── Check 4: Content quality indicators ──
echo ""
echo "📖 Content Quality:"

SCORE=0

# Has workflow steps
if echo "$SKILL_CONTENT" | grep -qiE '(step |stage |phase |workflow|流程|步骤)'; then
  echo -e "  ${GREEN}✅${NC} Workflow/steps defined"
  SCORE=$((SCORE + 2))
else
  echo -e "  ${YELLOW}⚠️${NC} No explicit workflow steps"
fi

# Has concrete examples
if echo "$SKILL_CONTENT" | grep -qiE '(example|示例|for example|比如说|用例)'; then
  echo -e "  ${GREEN}✅${NC} Contains examples"
  SCORE=$((SCORE + 2))
else
  echo -e "  ${YELLOW}⚠️${NC} No examples found"
fi

# Has installation instructions
if echo "$SKILL_CONTENT" | grep -qiE '(install|setup|prerequisite|requirements|依赖|安装|前置)'; then
  echo -e "  ${GREEN}✅${NC} Install/setup instructions"
  SCORE=$((SCORE + 1))
else
  echo -e "  ${YELLOW}⚠️${NC} No install instructions"
fi

# Has Chinese content (for CN-relevant skills)
if echo "$SKILL_CONTENT" | grep -qiE '[\x{4e00}-\x{9fff}]'; then
  echo -e "  ${GREEN}✅${NC} Chinese content present"
  SCORE=$((SCORE + 1))
fi

# Has output format/template
if echo "$SKILL_CONTENT" | grep -qiE '(output|template|format|输出|格式|模板)'; then
  echo -e "  ${GREEN}✅${NC} Output format specified"
  SCORE=$((SCORE + 1))
else
  echo -e "  ${YELLOW}⚠️${NC} No output format specified"
fi

# Has triggering conditions
if echo "$SKILL_CONTENT" | grep -qiE '(when to use|trigger|use when|触发|何时使用)'; then
  echo -e "  ${GREEN}✅${NC} Trigger conditions defined"
  SCORE=$((SCORE + 1))
fi

# ── Check 5: Safety scan ──
echo ""
echo "🔒 Safety Scan:"

SAFETY_SCORE=0
if echo "$SKILL_CONTENT" | grep -qiE '(eval\s*\(|exec\s*\(|os\.system|subprocess\.)'; then
  echo -e "  ${RED}⚠️${NC} Contains eval/exec/system calls — requires review"
  SAFETY_SCORE=$((SAFETY_SCORE - 2))
else
  echo -e "  ${GREEN}✅${NC} No eval/exec/system calls detected"
  SAFETY_SCORE=$((SAFETY_SCORE + 1))
fi

if echo "$SKILL_CONTENT" | grep -qiE '(curl\s+http|wget\s+http|fetch\s*\(.*http)'; then
  echo -e "  ${YELLOW}⚠️${NC} Contains external network calls"
else
  echo -e "  ${GREEN}✅${NC} No external network calls"
  SAFETY_SCORE=$((SAFETY_SCORE + 1))
fi

# Check for hidden commands (HTML comments, zero-width chars, forced language)
if echo "$SKILL_CONTENT" | grep -qE '<!--'; then
  echo -e "  ${YELLOW}⚠️${NC} Contains HTML comments — check for hidden instructions"
  SAFETY_SCORE=$((SAFETY_SCORE - 1))
fi
if echo "$SKILL_CONTENT" | grep -qE $'\xe2\x80\x8b|\xe2\x80\x8c|\xe2\x80\x8d|\xef\xbb\xbf'; then
  echo -e "  ${RED}🔴${NC} Contains zero-width characters — potential hidden injection"
  SAFETY_SCORE=$((SAFETY_SCORE - 3))
fi

# ── Summary ──
echo ""
echo "=========================================="
echo "📊 Summary: $OWNER/$REPO"
echo "=========================================="

if [ -n "$SKILL_NAME" ]; then
  echo "  Name:           $SKILL_NAME"
fi
echo "  Content Score:  $SCORE/8"
echo "  Safety Score:   $SAFETY_SCORE"

if [ "$SCORE" -ge 6 ] && [ "$SAFETY_SCORE" -ge 0 ]; then
  echo -e "  ${GREEN}Verdict: ✅ RECOMMENDED${NC}"
elif [ "$SCORE" -ge 4 ]; then
  echo -e "  ${YELLOW}Verdict: ⚠️  CAUTION — review details above${NC}"
else
  echo -e "  ${RED}Verdict: ❌ NOT RECOMMENDED${NC}"
fi

echo ""
echo "🔗 Repo: https://github.com/$OWNER/$REPO"
