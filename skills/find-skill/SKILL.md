---
name: find-skill
description: >-
  Multi-source skill discovery using ClawHub, skills.sh, and GitHub web search (via smart-search DDGS).
  Uses multi-round query strategy: Chinese + English variants → search all sources → inspect quality → expand.
  Triggers on: "find a skill for X", "search for skills", "is there a skill for X",
  "帮我找技能", "搜索技能", "有没有xxx的skill", or any request to discover agent capabilities.
  Not for: creating skills (use skill-creator), general web search (use smart-search), troubleshooting skills.
---

# Find Skill (v2) — Multi-Source Skill Discovery

Uses a **multi-round search methodology** based on proven discovery patterns:

1. Generate query variants (Chinese + English + `site:github.com`)
2. Search 3 sources in parallel: ClawHub + skills.sh + GitHub web
3. Inspect candidate repos for SKILL.md quality
4. Expand search based on discovered concepts

## Quick Use

```bash
# Quick 3-source search
scripts/search-skills.sh "矛盾论 AI agent"

# Multi-query batch (pipe-delimited)
scripts/search-skills.sh --multi "矛盾论 agent|dialectical thinking|principle contradiction"

# GitHub-only search
scripts/search-skills.sh --github "strategic thinking skill"
```

## Deep Pipeline (Recommended)

```bash
# Full pipeline: search → inspect → report
scripts/full-skill-search.sh "矛盾论 AI agent" --depth deep

# Quick pipeline: search only
scripts/full-skill-search.sh "strategic thinking" --depth quick
```

## Inspect Candidate Skills

Once you find candidate repos, inspect their SKILL.md quality:

```bash
scripts/inspect-github-skill.sh openclaw/skills
scripts/inspect-github-skill.sh https://github.com/openclaw/skills/tree/main/skills/tavily-search
```

The inspection checks: SKILL.md existence, frontmatter completeness, bundled resources, content quality (workflow/examples/triggers), and safety (eval/calls/zero-width chars).

## Search Sources

| # | Source | Tool | Language | Best For |
|---|--------|------|----------|---------|
| 1 | **ClawHub CN** | `clawhub search` | CN+EN | Published, installable skills |
| 2 | **skills.sh** | `npx skills find` | EN | Community registry |
| 3 | **GitHub Web** | `smart-search DDGS` | CN+EN | Unpublished/in-development skills |

Source 3 uses `smart-search` skill's `scripts/ddgs_search.py` with `site:github.com` scope.
Requires: `python3.12` and the ddgs_search.py script installed.

## Multi-Query Strategy

For complex topics, the search script automatically generates query variants:

```bash
# Internal logic: when you search "矛盾论 agent"
# It generates:
#   1. "矛盾论 agent"                    (original)
#   2. "dialectical thinking agent"      (English equivalent)
#   3. "site:github.com 矛盾论 skill"    (GitHub search)
#   4. "\"SKILL.md\" 矛盾论"             (direct SKILL.md search)
#   5. "site:github.com dialectical"     (GitHub English)
```

For manual multi-query, use:

```bash
scripts/search-skills.sh --multi "原始概念|english variant|site:github.com variant"
```

## Query Strategy Reference

See `references/query-strategies.md` for the full methodology including:
- **Multi-language keyword matrix** (Chinese + English for each concept)
- **Concept expansion chain** (found repo → search its referenced concepts)
- **Intent classification search** (framework vs installable vs agent-ready)
- **Follow-up signals** (what to search after finding a candidate)
- **⚠️ Semantic search trap** — vector scores ≠ relevance. Always read SKILL.md to verify.
- **⚠️ Chinese concepts need English keywords** — GitHub repos use English. See the concept→keyword mapping table.
- **Verification cross-check** (ClawHub + skills.sh + GitHub + inspect)

## Safety Notes

When inspecting skills from unknown authors:

1. **Always run `inspect-github-skill.sh`** before installing — it catches zero-width chars, hidden HTML comments, eval/system calls
2. **Check `SKILL.md` for shadow functions**: does the description match the actual instructions?
3. **Prefer ClawHub-published skills** over raw GitHub repos (ClawHub has basic validation)
4. **skills.sh skills** include Snyk/Socket security risk assessment in search output

## Install Found Skills

```bash
# From ClawHub → skill marketplace
cd candidate-skills/skills
clawhub install <name> --registry https://cn.clawhub-mirror.com

# From skills.sh
npx skills add <owner/repo@skill> -g -y
```

## When Nothing Found

1. Try broader concepts or Chinese + English variants
2. Search directly on GitHub: `site:github.com <keyword> SKILL.md`
3. Offer to create a custom skill using `skill-creator`
