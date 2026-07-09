---
name: clawhub-publisher
description: |
  Publish, update, and manage agent skills on ClawHub.com. Handles the full publishing workflow: pre-flight checks, sensitive-info scanning, version bumping, single or batch publishing via the clawhub CLI.
  Use when: (1) publishing a skill to ClawHub for the first time, (2) updating an existing published skill with a new version, (3) batch-syncing multiple local skills to ClawHub, (4) checking the publish status or scan results of published skills.
  Requires: clawhub CLI (npm i -g clawhub), logged in with `clawhub login`, and MIT-0 publisher license accepted at clawhub.ai.
  Not for: searching/installing skills from ClawHub (use clawhub skill), managing OpenClaw packages, non-ClawHub publishing platforms.
metadata:
  openclaw:
    requires:
      bins: [clawhub]
    install:
      - id: node
        kind: node
        package: clawhub
        label: Install ClawHub CLI
---

# ClawHub Publisher

Publish skills to [ClawHub](https://clawhub.com), the skill registry for AI agents.

## Prerequisites

```bash
npm i -g clawhub          # Install CLI
clawhub login             # GitHub OAuth login
clawhub whoami            # Verify: should print your handle
```

First-time publishers must also accept the **MIT-0 license**:
1. Visit https://clawhub.ai
2. Sign in with GitHub
3. Follow the prompt to accept the publisher agreement
4. Only needed once per account

## Workflow

### Step 1 — Pre-flight Check

Before publishing anything, verify the environment:

```bash
# Is CLI installed and logged in?
if ! command -v clawhub &>/dev/null; then echo "❌ clawhub not installed"; fi
if ! clawhub whoami &>/dev/null; then echo "❌ Not logged in"; fi

# Is this a valid skill directory?
# Must have SKILL.md and at least one other file
ls "$SKILL_DIR/SKILL.md" &>/dev/null || echo "❌ Missing SKILL.md"
```

Check the installed CLI version (v0.19+ recommended for `clawhub sync` support):

```bash
clawhub --cli-version
```

### Step 2 — Sensitive Info Scan

Scan for common leak vectors before publishing. Run these checks on the skill directory:

**Check 1: API keys / tokens**
```bash
grep -rnE '(sk-[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{20,}|api[-_]?key|API[-_]?KEY|Bearer\s+[a-zA-Z0-9]{20,})' "$SKILL_DIR" \
  --include="*.md" --include="*.py" --include="*.sh" --include="*.json" --include="*.yaml" --include="*.toml" \
  2>/dev/null | grep -iv "placeholder\|example\|your_" && echo "⚠️ Potential credential found"
```

**Check 2: Internal hostnames / IPs**
```bash
grep -rnE '(192\.168\.|10\.|172\.1[6-9]\.|172\.2[0-9]\.|172\.3[0-1]\.|127\.0\.|localhost)' "$SKILL_DIR" \
  --include="*.md" --include="*.py" --include="*.sh" --include="*.json" \
  2>/dev/null | grep -iv "example\.\|placeholder\b" && echo "⚠️ Internal IP/host found"
```

**Check 3: Absolute paths that look like local dev setup**
```bash
grep -rnE '(\/Users\/|\/home\/|\/root\/)' "$SKILL_DIR" \
  --include="*.md" --include="*.py" --include="*.sh" --include="*.json" \
  2>/dev/null | grep -iv "example\|placeholder\|template" && echo "⚠️ Absolute path found"
```

**Check 4: Personal names / internal references**
```bash
grep -rnE '(myemail|myname|mycompany|internal\b|staging\.|dev\.)' "$SKILL_DIR" \
  --include="*.md" --include="*.py" --include="*.sh" \
  2>/dev/null && echo "⚠️ Potential internal reference found"
```

Alternatively, use ClawHub's built-in scanner:

```bash
clawhub scan "$SKILL_DIR" --json
```

> ⚠️ Fix any findings before publishing. Common fixes: replace absolute paths with `{{SKILL_DIR}}`, replace hardcoded examples with `example.com`, remove keys.

### Step 3 — Read Current Version

Extract the SemVer version from the skill's metadata. The SKILL.md YAML front matter may optionally contain a `version` field. If none is set, start at `1.0.0`.

For the openclaw-skills monorepo, track versions in a convention:
- First publish → `1.0.0`
- Minor updates (new features) → bump minor
- Bug fixes / docs → bump patch

### Step 4 — Publish

**Single skill:**

```bash
clawhub publish "$SKILL_DIR" \
  --slug "$SLUG" \
  --name "$NAME" \
  --version "$VERSION" \
  --changelog "$CHANGELOG" \
  --tags "latest"
```

Key things `clawhub publish` handles:
- Uploads all files under the directory
- Creates/updates the skill on the registry
- `--slug` becomes the unique identifier (lowercase, hyphens only)
- `--tags latest` makes it appear in search/explore

**Batch sync (multiple skills at once):**

If skills are organized under a parent directory, `clawhub sync` can scan and publish/update them in one shot:

```bash
# Preview first
clawhub sync --dry-run

# Publish all new/updated
clawhub sync --all

# With auto version bump
clawhub sync --all --bump patch --changelog "Bug fixes and improvements"
```

`clawhub sync` detects changes by hashing local files and comparing with registry versions.

### Step 5 — Verify

```bash
# Inspect the published skill metadata
clawhub inspect "$SLUG"

# Run ClawHub's security scanner on the published version
clawhub scan --slug "$SLUG"

# Search to confirm it appears
clawhub search "$SLUG"
```

## Publishing from the openclaw-skills Monorepo

The repo https://github.com/mayf3/openclaw-skills organizes skills under `skills/<name>/`. To publish a specific skill:

```bash
SKILL_REPO="/path/to/openclaw-skills"
SKILL="<skill-name>"
SKILL_DIR="$SKILL_REPO/skills/$SKILL"

# 1. Pre-flight
clawhub whoami

# 2. Sensitive scan
clawhub scan "$SKILL_DIR" --json

# 3. Publish
clawhub publish "$SKILL_DIR" \
  --slug "$SKILL" \
  --name "Human-Readable Name" \
  --version "1.0.0" \
  --changelog "Initial release"
```

## Version Bump Convention

| Change type | Bump | Changelog example |
|-------------|------|-------------------|
| Initial release | `1.0.0` | "Initial release" |
| New feature / reference | minor → `1.1.0` | "Added fact-check reference docs" |
| Bug fix / docs | patch → `1.0.1` | "Fixed typos in SKILL.md" |
| Breaking change | major → `2.0.0` | "Restructured workflow steps" |

## Updating Published Skills

**Option A — Single skill publish (explicit version):**

```bash
clawhub publish "$SKILL_DIR" \
  --slug "$SLUG" \
  --name "$NAME" \
  --version "1.1.0" \
  --changelog "New features"
```

> ⚠️ Versions are immutable. Once `1.0.0` is published, you cannot republish `1.0.0`. Always bump.

**Option B — Batch sync (automatic detection):**

```bash
cd "$SKILL_REPO"
clawhub sync --all --bump patch --changelog "Bug fixes and improvements"
```

`clawhub sync` detects which local skills differ from their published versions by file hash, and only publishes those.

## Dependency Publishing Order

When publishing multiple related skills, publish in this order:

1. **review-common-core** (shared engine, no deps)
2. **review-diagnostics** → references review-common-core
3. **video-script-pacing-reviewer** → references review-common-core
4. **gpt-review** → requires brave-browser-agent (publish independently)
5. Everything else

> Dependencies between skills are informational for users, not enforced by ClawHub. Users install skills separately.

## Common Issues

| Issue | Fix |
|-------|-----|
| `MIT-0 license not accepted` | Visit clawhub.ai → sign in with GitHub → accept the publisher agreement |
| `version 1.0.0 already exists` | Bump version, you cannot overwrite published versions |
| `not logged in` | Run `clawhub login` |
| `--slug is required` | Always provide `--slug` with lowercase hyphenated name |
| `Scan found secrets` | Remove secrets from files, or add to `.clawhubignore` |

## Script Usage (Quick Action)

For a quick one-shot publish of a single skill:

```bash
# From workspace
python3 scripts/publish.py --skill smart-search --version 1.1.0 --changelog "Added JSON Lines output"
```

Or without the script, just use the CLI directly — the script is only needed for more complex multi-step workflows.
