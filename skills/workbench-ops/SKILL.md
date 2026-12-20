---
name: workbench-ops
description: |
  Mayf3 本地工作台注册中心与全域 20 工作台协同操作规范（纯本地回环闭环）。
  覆盖：总门户（18900）、写作（17231）、发布（18770）、播客（8776）、视频（8300）、观测（8795）、知识库（8000）、认知审计（7781）、个人助理（18768）、协作审阅（18776）、流量监控（18791）及 CTO/HR 自治理闭环 SOP。
  适用角色：全部内容生产、发布运营、HR 治理、CTO/研发、ITOps、QA、Skill 工程与个人效率 Agent。
---

# 本地工作台协同与自治理操作规范（Workbench Ops v2）

所有本地工作台均运行在本机回环地址（`localhost`），由总门户（端口 `18900`）统一注册与探活，不依赖公网域名。

## 1. 先查表、再干活（总门户 18900）

不确定端口或服务在线状态时，优先调用总门户只读接口：
- `GET /api/registry`（端口 `18900`）：获取 20 个工作台完整元数据与仓库路径
- `GET /api/status`（端口 `18900`）：获取各端口实时探活状态

## 2. 全域 20 工作台目录速查

### A. 内容生产与发布（8 个）
| 工作台 ID | 端口 | 职责与核心接口 | 归属角色 |
| :--- | :--- | :--- | :--- |
| `article-review-platform` | `17231` | 写作、审稿与每日随想（`/api/articles`、`/api/daily-thoughts`，须带 `workflow_instance_id`） | `agt_blog-agent`, `agt_writing-style-analyst-agent`, `agt_daily-thought-agent`, `agt_content-ops-agent` |
| `publish` | `18770` | 多平台发布打包与**人工审批门禁**（`POST /api/releases/build-article`、`GET /api/releases/:id/validate`） | `agt_article-publisher-agent`, `agt_podcast-producer-agent`, `agt_build-in-public-agent`, `agt_video-producer` |
| `podcast-workbench-v2` | `8776` | 播客制作工作台 V2 | `agt_podcast-producer-agent`, `agt_research-agent` |
| `video-workbench` | `8300` | 傻瓜式视频生产工作台 | `agt_video-producer` |
| `comfy-production` | `8190` | ComfyUI 视觉与素材生产工作台 | `agt_video-producer`, `agt_video-model-expert` |
| `podcast-topic-search` | — | 播客选题库（静态/本地工具） | `agt_podcast-producer-agent`, `agt_research-agent` |
| `podcast-annual-workbench` | — | 播客年度复盘与建模工作台 | `agt_podcast-producer-agent` |
| `ai-academic-podcast-map` | — | 播客知识地图（只读线上展示站） | 只读展示 |

### B. 治理、观测与研发（7 个）
| 工作台 ID | 端口 | 职责与核心接口 | 归属角色 |
| :--- | :--- | :--- | :--- |
| `portal` | `18900` | 总门户（`/api/registry`、`/api/status`、`/api/rescan`） | `agt_hr-agent`, `agt_cto-agent`, `agt_itops-agent` |
| `wf-observer` | `8795` | **纯只读工作流观测台**（`/api/runs`、`/api/scheduler`、`/api/t7`、`/api/workbench-health`） | `agt_hr-agent`, `agt_cto-agent`, `agt_qa-reviewer` |
| `personal-cowork-review` | `18776` | 多仓库协作审阅台（ASO） | `agt_cto-agent`, `agt_arch-reviewer`, `agt_qa-reviewer` |
| `ikuuu-traffic-monitor` | `18791` | 上游代理与流量监控台 | `agt_itops-agent`, `agt_cto-agent` |
| `adc-v2` | — | ADC V2 研发交付控制台 | `agt_cto-agent`, `agt_agent-dev-engineer` |
| `architecture-portal` | — | 系统架构门户 | `agt_arch-reviewer`, `agt_cto-agent` |
| `disk-audit-workbench` | — | 磁盘审计工作台 | `agt_itops-agent` |

### C. 知识、认知与个人助理（5 个）
| 工作台 ID | 端口 | 职责与核心接口 | 归属角色 |
| :--- | :--- | :--- | :--- |
| `llm-wiki` | `8000` | 本地知识库（调研/随想/周报沉淀入口） | `agt_daily-thought-agent`, `agt_needs-radar-agent`, `agt_trend-tracker` |
| `personal-cognition-audit` | `7781` | 个人认知审计台 | `agt_ceo-agent`, `agt_soul-questioner-agent` |
| `personal-workbench` | `18768` | 个人助理与待办清账工作台 | `agt_efficiency-agent` |
| `live-conversation-copilot` | `18821` | 实时对话副驾 | 交互工具 |
| `hardware-workbench` | `8135` | 硬件实验室工作台（DIY Lab） | `agt_3d-print-agent` |

## 3. 发布台（18770）鉴权与人工门禁硬规则

1. **鉴权方式**：调用 `18770` 任何受保护接口时，从 `/Users/yanfenma/workspace/project/publish/var/api-token` 读取密钥并放入请求头 `X-Distribution-Token`；**严禁在日志、终端输出、提交记录或消息中打印或回显该密钥**。
2. **人工审批门禁（不可绕过）**：Agent 最多执行到建包（`PACKAGED`）与校验（`validate` 通过），**严禁调用审批或外部平台自动发布接口**。未审批调用 `schedule` 会被强拦返回 `409 APPROVAL_REQUIRED`。

## 4. CTO / ITOps / HR / QA 自治理闭环 SOP

当 `agt_cto-agent`、`agt_itops-agent`、`agt_hr-agent`、`agt_qa-reviewer` 或 `agt_skill-engineer-agent` 处理 Debug 单或治理单时，必须遵循 `agent-development-governance` 仓库中的《无人值守自治理规范（v1.0）》：

1. **先查 L0 熔断（防误治）**：调用 `wf-observer`（`8795`）的 `GET /api/workbench-health` 或运行 `python3 /Users/yanfenma/workspace/project/agent-development-governance/tools/governance/verify_governance_patch.py`。若 `l0CircuitOpen == true`（如上游代理 `12000` 不可达或凭据 TTL 不足），**立即短路停止开治理单**，交由 L0/ITOps 恢复底座。
2. **只认真实哈希工作区（禁止改兜底目录）**：所有 Agent 契约文件路径以 `/Users/yanfenma/.local/services/agent-core/primary-workspaces.json` 与 `governance-ssot.json` 为准（`/Users/yanfenma/.openclaw/groups/workspace-oc_<hash>/AGENTS.md`），严禁修改 `~/.local/services/agent-core/workspaces/agt_*/` 兜底模板。
3. **硬安全不变量（$\mathcal{I}_1$–$\mathcal{I}_4$）**：
   - 不越权修改非本域对象，不代其他 assignee 执行业务 transition；
   - 严守行数红线：`AGENTS.md <= 150`、`MEMORY.md <= 150`、`SOUL.md <= 80`，且禁止残留已废弃端口（`3100`、`5174`）；
   - 任何代码改动必须在隔离 `git worktree` 中完成并跑通测试，合入前保留可回滚锚点；
   - 同一根因连续 2 次（$K_{\max}=2$）未使势能 $V$ 严格下降时自动熔断并升级 `HUMAN_GATE`。
