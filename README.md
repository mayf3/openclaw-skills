# OpenClaw Skills by mayf3

A collection of original, handcrafted skills for [OpenClaw](https://github.com/openclaw/openclaw) AI agents.

These skills are designed to be practical, well-structured, and ready to use. Each skill follows the [AgentSkills specification](https://docs.openclaw.ai).

## Skills

### 🌐 Browser Automation

| Skill | Description |
|-------|-------------|
| [brave-browser-agent](skills/brave-browser-agent/) | Control Brave Browser via CDP — content extraction, screenshots, JS execution, anti-detection clicks, React/Vue framework-aware interaction |
| [gpt-image-gen](skills/gpt-image-gen/) | Generate images with ChatGPT's GPT-Image-2 via browser automation |
| [gemini-image-gen](skills/gemini-image-gen/) | Generate images with Google Gemini's free Imagen via browser automation |
| [add-to-cart](skills/add-to-cart/) | Multi-platform add-to-cart automation (Taobao, JD, Pinduoduo, Xianyu) via CDP |

### 🚀 ClawHub Publishing

| Skill | Description |
|-------|-------------|
| [clawhub-publisher](skills/clawhub-publisher/) | Publish, update, and manage skills on ClawHub — pre-flight checks, sensitive-info scanning, version bumping, single or batch publishing |

### 🔍 Search & Research

| Skill | Description |
|-------|-------------|
| [smart-search](skills/smart-search/) | Multi-engine search with auto-fallback, result parsing, and quality scoring via DDGS |

### 🤖 AI Consultation

| Skill | Description |
|-------|-------------|
| [ask-gemini](skills/ask-gemini/) | Upload local screenshots to a logged-in Gemini session in Brave via CDP — visual review with archived answers |
| [ask-gpt](skills/ask-gpt/) | Send text or images to a logged-in ChatGPT session via CDP — new-reply verification and archived answers (for article review, see gpt-review) |

### ✍️ Article Review & Diagnostics

| Skill | Description |
|-------|-------------|
| [review-common-core](skills/review-common-core/) | Shared review framework — segment annotation, fact-checking, holistic review, sensitivity checklists |
| [review-diagnostics](skills/review-diagnostics/) | Review diagnostic toolset — fact-checking, reader simulation, structural analysis, anti-AI-flavor detection |
| [gpt-review](skills/gpt-review/) | Automated ChatGPT review via CDP — send prompts, extract full responses, cross-reference with primary review |
| [video-script-pacing-reviewer](skills/video-script-pacing-reviewer/) | Review video script pacing — timing, visual-narration sync, hook transitions, platform adaptation |
| [article-review-platform](skills/article-review-platform/) | Companion guide for the article-review-platform local backend — manage articles, review workflow, multi-platform publishing |

### 📑 Presentation & Deck

| Skill | Description |
|-------|-------------|
| [editorial-tech-deck](skills/editorial-tech-deck/) | Editorial-style Chinese tech-talk decks — editable PPTX via pptxgenjs + per-page speaker script, navy/teal/gold system, framework-based pages, review checklists, media & version workflow |
| [step-gated-deck-animation](skills/step-gated-deck-animation/) | Turn a finalized deck into click-by-click / auto-slow step-gated playback — extract slide elements, split steps by speaker script (▶ marks), validate element-to-step coverage, hand off to a renderer |

### 📚 Learning & Knowledge

| Skill | Description |
|-------|-------------|
| [daily-learning](skills/daily-learning/) | Standardized daily learning framework — study → notes → wiki ingestion → review |
| [learning-review](skills/learning-review/) | Post-learning review, weekly internalization, application tracking, archive & compress |

### 🛒 Daily Utilities

| Skill | Description |
|-------|-------------|
| [shopping-list](skills/shopping-list/) | Persistent shopping list management with categories, priorities, and store tracking |

## Installation

Each skill can be installed individually. Choose one:

**Option A: Clone the whole repo**
```bash
git clone https://github.com/mayf3/openclaw-skills.git
# Then copy or symlink desired skills to your OpenClaw workspace
```

**Option B: Copy a single skill**
```bash
# Copy to your workspace skills directory
cp -r skills/<skill-name> ~/.openclaw/skills/
```

## Dependencies

Some skills depend on others:

- `gpt-image-gen`, `gemini-image-gen`, `add-to-cart` → require `brave-browser-agent`
- `gpt-review` → requires `brave-browser-agent` + ChatGPT logged in
- `daily-learning` → optionally uses `smart-search` for research
- `find-skill` → depends on `smart-search` for GitHub skill web search
- `learning-review` → designed as companion to `daily-learning`
- `review-diagnostics`, `video-script-pacing-reviewer` → reference `review-common-core`
- `clawhub-publisher` → requires `clawhub` CLI (npm i -g clawhub)

## License

MIT

## Contributing

These are personal skills shared for the community. Issues and suggestions welcome!
 personal skills shared for the community. Issues and suggestions welcome!
