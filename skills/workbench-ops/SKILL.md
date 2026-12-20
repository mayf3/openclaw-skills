---
name: workbench-ops
description: |
  Mayf3 本地工作台注册中心与全域工作台协同操作规范（纯本地 127.0.0.1 闭环）。
  覆盖：总门户查表（18900）、写作（17231）、多平台发布（18770）、播客制作（8776）、视频生产（8300）、只读观测（8795）。
  适用角色：所有参与工作流生产、审稿、发布与治理巡检的 Agent。
---

# 本地工作台协同与路由规范（Workbench Ops）

所有工作台均运行在本机 `127.0.0.1`，由总门户（`18900`）统一注册与探活，不依赖公网域名。

## 1. 先查表、再干活（总门户 18900）
不确定端口或服务是否在线时，优先调用：
```bash
curl -s http://127.0.0.1:18900/api/registry   # 20 个工作台完整元数据与 API 清单
curl -s http://127.0.0.1:18900/api/status     # 各端口实时在线探活状态
```

## 2. 核心工作台端点速查

| 领域 | 工作台 | 入口 | 核心端点 |
|---|---|---|---|
| 总门户 | `portal` | `http://127.0.0.1:18900` | `GET /api/registry`, `GET /api/status`, `POST /api/rescan` |
| 写作与审稿 | `article-review-platform` | `http://127.0.0.1:17231` | `GET /api/daily-thoughts`, `POST/PUT /api/articles`（带 `workflow_instance_id`） |
| 多平台发布 | `publish` (CDW) | `http://127.0.0.1:18770` | `POST /api/releases/build`（播客）, `POST /api/releases/build-article`（文章）, `GET /api/releases/{id}/validate` |
| 播客制作 | `podcast-workbench-v2` | `http://127.0.0.1:8776` | `GET /api/health`, `GET /api/handoffs`, `GET /api/narrative/projects`, `GET /api/editor/projects` |
| 视频生产 | `video-workbench` | `http://127.0.0.1:8300` | `GET /api/health`, `GET /api/jobs`, `POST /api/generate` |
| 工作流观测 | `wf-observer` | `http://127.0.0.1:8795` | `GET /api/runs`, `GET /api/scheduler`, `GET /api/t7`（只读） |

## 3. 发布工作台（18770）鉴权与安全红线
- 除 `/api/health` 外，调用 `18770` 的 API 需携带请求头 `X-Distribution-Token`，从本机 `/Users/yanfenma/workspace/project/publish/var/api-token` 读取（**严禁在日志、消息、工单或回复中回显 token 内容**）。
- **文章建包示例**：
```bash
TOKEN=$(cat /Users/yanfenma/workspace/project/publish/var/api-token)
curl -s -X POST "http://127.0.0.1:18770/api/releases/build-article" \
  -H "Content-Type: application/json" \
  -H "X-Distribution-Token: $TOKEN" \
  -d '{
    "title": "文章标题",
    "slug": "article-slug",
    "markdown": "# 正文...",
    "article_id": "123",
    "workflow_instance_id": "<instanceId>",
    "target_platforms": ["wechat_article", "manual"]
  }'
```
- **不可逾越的红线**：Agent 只能执行「建不可变发布包（`build` / `build-article`）+ 校验完整性（`validate`）+ 生成审批请求（`request-approval`）」。**绝不允许 Agent 自行调用 `approve` 或冒充人工确认自动外发到任何外部平台**。

## 4. 治理与溯源约定
- 凡是由 `svc-workflow` 驱动的产物，写入工作台时必须携带 `workflow_instance_id`（及当前 `workflow_node_id`），并在节点提交输出中回填工作台产物 ID（如 `article_id`、`release_id`），供观测工作台（`8795`）与 HR L4 治理巡检核验。
