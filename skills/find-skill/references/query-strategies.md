# Skill Discovery Query Strategies

Based on the user's proven methodology for finding deep, high-quality skills.

## Core Principle

> Don't just search once. Search in rounds: broad → inspect → expand → classify.

## Strategy 1: Multi-Language Keyword Matrix

For every concept, generate a matrix of Chinese + English queries:

| Round | Chinese | English | Combined |
|-------|---------|---------|----------|
| 1 | 矛盾论 AI agent | On Contradiction prompt skill | site:github.com "矛盾论" AI |
| 2 | 主要矛盾 分析 skill | dialectical analysis agent | site:github.com "dialectical" agent |
| 3 | 矛盾转化 实践 | principal contradiction AI | dialectical-thinking prompt skill |

**Pattern**: `site:github.com <concept> <context:skill/agent/prompt>`

## Strategy 2: Concept Expansion Chain

After finding a candidate, expand along its concept chain:

```
Initial find: dialectical-thinking
  → related: "qiushi-skill" (调查研究)
    → related: "contradiction analysis"
      → related: "systems-thinking"
        → related: "mao selected works skill"
```

**How**: Search the candidate's README for referenced concepts, then search those.

## Strategy 3: Intent Classification Search

Tailor the query structure to what you're looking for:

| Intent | Query Pattern | Example |
|--------|--------------|---------|
| Pure cognitive framework | `<concept> framework thinking` | "dialectical thinking framework" |
| Installable skill | `<concept> skill SKILL.md` | "矛盾论 skill SKILL.md" |
| Agent-ready | `<concept> agent prompt` | "contradiction analysis agent" |
| Open source implementation | `site:github.com <concept>` | `site:github.com "principal contradiction"` |
| Academic foundations | `<concept> paper method` | "dialectical analysis method paper" |

## Strategy 4: Follow-up Search Signals

After inspecting a repo, use what you found to fuel follow-up searches:

| Signal Found | Follow-up Query |
|-------------|----------------|
| References another concept | Search that concept |
| Mentions a specific methodology | Search `site:github.com "<methodology>" skill` |
| Has unusual/unique keyword | Search that keyword alone |
| GitHub organization has multiple skills | Browse `site:github.com/<org> SKILL.md` |

## Strategy 5: Semantic Search Trap — Don't Trust Titles

**ClawHub 的 vector search 是语义搜索，不是关键词匹配。** 搜"矛盾论"可能返回 fishing-master 和 dream-tracker，因为"意思相近"而不是"关键词匹配"。

**应对方法：**
- 搜到候选后，必须读 SKILL.md 确认实际内容，不能只看标题和评分
- 高评分 ≠ 高相关性。vector score 只表示语义距离，不表示功能匹配
- 使用 `inspect-github-skill.sh` 脚本打开仓库检查描述的真实内容

## Strategy 6: Use English Keywords for Chinese Concepts

**GitHub 代码仓库里很少用中文作文件名或 README 标题。** 搜 `site:github.com 矛盾论` 效果差，因为仓库里用的是英文。

**映射表（中文概念 → 英文搜索关键词）：**

| 中文概念 | 英文搜索关键词 |
|---------|--------------|
| 矛盾论 | "On Contradiction" Mao, dialectical materialism, dialectical analysis |
| 实践论 | "On Practice" Mao, epistemology, practice-theory |
| 群众路线 | mass line, mass-line, collect-synthesize-validate |
| 实事求是 | seek truth from facts, practical realism |
| 调查研究 | investigation research, fact-finding |
| 游击战/战略 | guerrilla warfare, strategic defense, Mao strategy |
| 统一战线 | united front, coalition strategy |

**搜索模式：**
```
site:github.com "On Contradiction" prompt skill agent
site:github.com "dialectical" agent skill SKILL.md
```

## Strategy 7: Verification Cross-Check

Once you find a candidate, verify its quality by cross-checking:

1. **ClawHub**: `clawhub search "<concept>" --registry https://cn.clawhub-mirror.com`
2. **skills.sh**: `npx skills find "<concept>"`
3. **GitHub**: `site:github.com "<skill-name>" SKILL.md`
4. **Direct repo check**: Use `inspect-github-skill.sh` to read the SKILL.md
