---
name: article-review-platform
description: |
  文章审阅与写作工作台（Article Review Platform，现网端口 17231）使用指南。
  覆盖：每日随想素材读取、文章创建与 workflow_instance_id 溯源绑定、审稿流转、以及定稿后交接给发布工作台（18770）。
  适用角色：agt_daily-thought-agent、agt_blog-agent、agt_writing-style-analyst-agent、agt_article-publisher-agent、agt_build-in-public-agent
  触发词：审阅平台、写作工作台、article review platform、daily-thoughts、17231、审稿、写稿
---

# 文章审阅与写作工作台使用指南（17231）

## 平台信息
- **API 与看板入口**：`http://127.0.0.1:17231`（总门户注册 ID：`article-review-platform`，可先查 `http://127.0.0.1:18900/api/registry` 确认在线状态）
- **仓库与部署**：`~/workspace/project/article-review-platform/`（现网 Canary：`com.article-review-canary`）
- **端到端闭环**：`GET http://127.0.0.1:17231/api/daily-thoughts`（读素材） → `POST http://127.0.0.1:17231/api/articles`（建稿并绑定 `workflow_instance_id`） → 审稿流转（`draft` → `in_review` → `approved`） → `POST http://127.0.0.1:18770/api/releases/build-article`（生成不可变发布包，等待人工审批）

## 文章状态流转
`draft` → `in_review` → `approved` → `publishing` → `published`

## API 速查

### 1. 健康检查
```bash
curl -s http://127.0.0.1:17231/api/health
```

### 2. 读取每日随想素材（优先走 API，文件系统仅作兜底）
```bash
# 按日期倒序列出最新随想（raw + distilled）
curl -s http://127.0.0.1:17231/api/daily-thoughts

# 读取指定日期随想原文
curl -s http://127.0.0.1:17231/api/daily-thoughts/2026-12-18
```

### 3. 创建文章（必须携带 Workflow 溯源字段）
```bash
curl -s -X POST "http://127.0.0.1:17231/api/articles" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "文章标题",
    "slug": "article-slug",
    "status": "draft",
    "project_path": "/path/to/project",
    "target_platforms": ["wechat_article", "zhihu"],
    "workflow_instance_id": "<svc-workflow instanceId>",
    "workflow_node_id": "<current nodeId>",
    "workflow_status": "in_progress",
    "source_thought_date": "2026-12-18"
  }'
```

### 4. 查询与更新状态
```bash
# 按状态或标题查询
curl -s "http://127.0.0.1:17231/api/articles?status=draft"
curl -s "http://127.0.0.1:17231/api/articles/{id}"
curl -s "http://127.0.0.1:17231/api/articles/{id}/content"

# 更新审稿/工作流状态
curl -s -X PUT "http://127.0.0.1:17231/api/articles/{id}" \
  -H "Content-Type: application/json" \
  -d '{"status": "in_review", "workflow_status": "in_review"}'
```

### 5. 定稿后交接发布工作台（18770）
文章达到 `approved` 后，交由 `workbench-ops` 协议调用 `POST http://127.0.0.1:18770/api/releases/build-article` 生成不可变 Release Package 并回填 `release_id`。**严禁绕过 18770 人工确认门禁自动外发到任何外部平台**。
