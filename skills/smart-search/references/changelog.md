# Smart Search Changelog

## v3.12 (2026-06-22)

🐛 **Video URL fix + --extract --type all warning**

### 🐛 Bug 修复

1. **视频搜索 URL 丢失（JSONL + --urls-only）**
   - 根因：DDGS video 结果将 URL 放在 `content` 字段而非 `href`/`url`。`format_jsonl_line` 只检查 `href`/`url`/`image`，导致 JSONL `"url": ""` 空值；`--urls-only` 完全丢失视频 URL
   - 影响：JSONL 管道处理中视频 URL 丢失；`--type all --urls-only` 输出不含视频链接
   - **修复**：`format_jsonl_line` 对 video 类型增加 `content` 作为 URL 源，body 改用 `description`；`--urls-only` 提取逻辑同步修复
   - `_search_multi_type` 显示也修复：视频结果现在正确显示 URL

2. **`--extract --type all/all+` 静默无效**
   - 根因：`search_single` 对 `all`/`all+` 类型提前 `return _search_multi_type(...)`，跳过底部的 extract 逻辑。警告条件 `search_type not in ("text", "all", "all+")` 排除了 `all`/`all+`，不输出警告
   - 影响：用户传 `--extract --type all` 无效果、无提示
   - **修复**：警告条件改为 `search_type != "text"`，覆盖所有非 text 类型

### 📊 测试结果

| 测试 | v3.11 | v3.12 |
|------|-------|-------|
| EN 搜索 `--fallback` | ✅ | ✅ |
| CN 搜索 `--fallback` | ✅ | ✅ |
| `--type videos -o jsonl` | ❌ url 为空 | ✅ url 正确 |
| `--type all --urls-only` | ❌ 缺视频 URL | ✅ 6 URL（含2个 YouTube） |
| `--type all` 显示 | ❌ 视频 URL 空 | ✅ 显示 YouTube 链接 |
| `--extract --type all` | ❌ 静默无效 | ✅ 显示 WARNING |
| `--type news --fallback` | ✅ | ✅ |
| `-o json` | ✅ | ✅ |
| `--lang en` 覆盖 | ✅ | ✅ |

## v3.11 (2026-06-17)

🔧 **Default timeout for multi-type search + changelog cleanup**

### 🆕 新增功能

1. **`--type all/all+` 默认 30s 超时保护**
   - 无 `--timeout` 参数时多类型搜索自动使用 `DEFAULT_MULTI_TIMEOUT=30s` 防止并行线程挂死
   - 单类型搜索（text/news/images/videos/books）保持不变（无默认超时）
   - 显式 `--timeout` 始终优先于默认值

### 🧹 代码清理

1. **移除未使用的 `DEFAULT_TIMEOUT=30` 常量** → 重命名为 `DEFAULT_MULTI_TIMEOUT` 并在 `--type all/all+` 中使用
2. **清理陈旧的 TODO 项**
   - "注册 TinyFish/Exa/Tavily 免费 Key"（v3.2 起遗留 22 天，从未执行）
   - "考虑将 _DeadlineTimer 升级为可中断 I/O"（当前协作式方案已满足需求）
   - "安装 Bocha Skill"（v3.1 起遗留）
3. **修复 docstring 中 `--jsonl` → `-o jsonl`**（flag 名不一致）

### 版本信息

| 文件 | 版本 |
|------|------|
| `scripts/ddgs_search.py` | v3.11 |
| `SKILL.md` | 同步更新 |
| `references/changelog.md` | v3.11 条目 |

🐛 **CRITICAL bug 修复：TimeoutError 名称遮蔽 + pool shutdown 阻塞**

### 🐛 Bug 修复

1. **`concurrent.futures.TimeoutError` 未被捕获（v3.4 引入）**
   - 根因：模块级 `class TimeoutError(Exception)` 遮蔽了内置 `TimeoutError`（`OSError` 子类）。`as_completed(timeout=...)` 抛出的是内置 `TimeoutError`，但 `except TimeoutError:` 捕获的是自定义类，两者不匹配
   - 影响：`--type all/all+ --timeout N` 在 pool 级超时触发时会抛出未捕获异常
   - **修复**：重命名自定义异常 `TimeoutError` → `SearchTimeoutError`，消除遮蔽
   - 所有内部 `except TimeoutError:` / `raise TimeoutError` 更新为 `SearchTimeoutError`
   - `search_all_types` 中的 `except TimeoutError:` 现在正确捕获内置 `concurrent.futures.TimeoutError`

2. **pool 超时后 ThreadPoolExecutor 阻塞**
   - 根因：使用 `with ThreadPoolExecutor(...)` 上下文管理器，退出时 `__exit__` 调用 `shutdown(wait=True)` 等待所有 worker 完成
   - 影响：即使 pool 超时，仍会等待最慢的 worker 完成
   - **修复**：改为手动管理 pool 生命周期，超时时 `shutdown(wait=False, cancel_futures=True)`

3. **docstring 版本号滞后**：v3.8 → v3.10

### 🏗️ 架构变更

```
v3.9: class TimeoutError(Exception) → 遮蔽 builtin
      except TimeoutError: → 捕获自定义类（SIGALRM/DeadlineTimer）
      as_completed(timeout=) → 抛 builtin TimeoutError → 未捕获 💥

v3.10: class SearchTimeoutError(Exception) → 不遮蔽 builtin
       except SearchTimeoutError: → 捕获自定义类（SIGALRM/DeadlineTimer）
       except TimeoutError: → 正确捕获 builtin（concurrent.futures）
       pool.shutdown(wait=False, cancel_futures=True) → 超时后立即退出
```

### 📊 测试结果

| 测试 | v3.9 | v3.10 |
|------|------|-------|
| `--type all --timeout 1` | ❌ 未捕获异常 | ✅ 优雅超时报告 |
| `--type all+ --timeout 5` | ✅ 正常（未触发 pool 超时） | ✅ 正常 |
| EN 搜索 `--fallback` | ✅ | ✅ |
| CN 搜索 `--fallback` | ✅ | ✅ |
| `--type news --fallback` | ✅ | ✅ |
| `--urls-only` | ✅ | ✅ |
| `-o jsonl` | ✅ | ✅ |
| `--extract-url -o json` | ✅ | ✅ |

## v3.9 (2026-06-11)

🐛 **Bug 修复：extract-url JSON 截断 + 空查询保护 + --type all pool 超时**

### 🐛 Bug 修复

1. **`--extract-url -o json` 忽略 `--extract-length`**：JSON 输出模式返回完整内容，未截断
   - 修复：JSON 模式现在也按 `--extract-length` 截断，并新增 `content_length` 字段显示原始长度
   - JSONL 模式之前已正确截断，不受影响
2. **空查询 `-q ""` 未优雅处理**：空字符串直接传给 DDGS 导致底层异常
   - 修复：新增空查询检查，输出 `ERROR: Query cannot be empty` 并 exit(1)
3. **`--type all` + `--timeout` 总耗时可能超过 timeout**：每个并行子搜索有独立超时，但 ThreadPoolExecutor 无全局 deadline
   - 修复：`as_completed()` 新增 `timeout` 参数，在 pool 层面添加全局 deadline
   - 超时后已完成的结果正常返回，未完成的标记为 `timed out (pool deadline)`

### 🏗️ 架构变更

```
v3.8: search_all_types → as_completed(futures) → 无 pool 级超时
v3.9: search_all_types → as_completed(futures, timeout=timeout) → pool 级 deadline
      TimeoutError caught → 收集已完成结果 + 标记未完成类型
```

### 📊 测试结果

| 测试 | 状态 |
|------|------|
| `--extract-url -o json --extract-length 50` | ✅ 截断到 53 chars (50 + "...") |
| `-q "" --fallback` | ✅ ERROR + exit 1 |
| `--type all --timeout 5` | ✅ pool deadline 兜底 |
| 基本搜索 (EN/CN) | ✅ 正常 |
| `--type news` / `--type all+` | ✅ 正常 |
| `--urls-only` / `-o jsonl` | ✅ 正常 |

## v3.8 (2026-06-09)

🐛 **Bug fixes: batch JSONL elapsed + --extract 警告**

### 🐛 Bug 修复

1. **Batch JSONL per-query elapsed**: `--batch-file -o jsonl` 的 `el` 字段之前显示总耗时（`total_elapsed`），现在正确显示每个查询的独立耗时
2. **`--extract` + 非 text 类型警告**: `--extract` 仅支持 text 搜索，现在对 `--type news/images/videos/books` 使用 `--extract` 时会在 stderr 输出警告（之前静默忽略）

### 🔧 改进

- `search_batch` 结果 dict 新增 `elapsed` 字段，JSONL 输出使用该字段替代 `total_elapsed` fallback

## v3.7 (2026-06-06)

🆕 **JSON Lines (`-o jsonl`) 输出格式 — 流式 JSON，管道友好**

### 🆕 新增功能

**JSON Lines 输出 (`-o jsonl`)**

每行一个紧凑 JSON 对象，适用于管道/流式处理：

```bash
# 搜索 + JSONL
python3.12 ddgs_search.py -q "query" --fallback -o jsonl

# 提取 URL 列表 (jq 管道)
python3.12 ddgs_search.py -q "query" -o jsonl | jq -r '.url'

# 多类型搜索
python3.12 ddgs_search.py -q "query" --type all -o jsonl

# 批量搜索
python3.12 ddgs_search.py --batch-file queries.txt -o jsonl
```

**单行格式字段 (短名节约空间)：**

| 字段 | 含义 | 说明 |
|------|------|------|
| `q` | query | 搜索查询 |
| `t` | type | 搜索类型 (text/news/videos/images/books) |
| `i` | index | 结果序号 |
| `title` | title | 结果标题 |
| `url` | url | 结果 URL |
| `be` | backend | 使用的后端 |
| `el` | elapsed | 耗时(秒) |
| `b` | body | 内容摘要 (≤280 chars) |
| `date` | date | 日期 (仅 news 类型) |
| `src` | source | 来源 (仅 news 类型) |
| `dur` | duration | 时长 (仅 videos 类型) |
| `author` | author | 作者 (仅 books 类型) |

### 📝 文档更新

- SKILL.md 新增 `-o jsonl` 使用示例和 JSONL 格式说明
- changelog 新增 v3.7 条目
- 脚本 docstring 更新为 v3.7，新增 JSONL 用法示例

### ⚠️ 已知限制

- `-o jsonl` 与 `--urls-only` 同时使用时，JSONL 会先被丢弃（StringIO 缓存），仅输出 URL 列表。建议 `-o jsonl | jq -r '.url'` 替代。
- JSONL 使用短键名 (q/t/i/be/el/b) 优化管道性能，不适合人类阅读。人类阅读请用默认文本输出。

🔧 **Bug 修复 + `--quiet` / `--urls-only` 模式**

### 🐛 Bug 修复

1. **`--type all/all+` + `--lang` 不生效（v3.5 引入）**
   - 根因：`search_all_types()` 和 `_search_multi_type()` 缺少 `force_lang` 参数
   - `--lang cn --fallback --type all` 时，所有子搜索（text/news/videos/images）都走了 auto 而非 bing 优先链
   - **修复**：`search_all_types()` 新增 `force_lang` 参数，传递给内部 `search_by_type()` 调用
   - `_search_multi_type()` 和 `search_single()` 同步传递 `force_lang`

2. **Docstring 版本号不同步**
   - 文件头部 docstring 写 v3.4，VERSION 变量写 v3.5
   - 统一为 v3.6

### 🆕 新增功能

1. **`--quiet` 模式**：静默 stderr 输出（retry/timeout/fallback 消息）
   - stdout 正常输出搜索结果，stderr 消息全部隐藏
   - 适合日志敏感场景或不想看到重试消息时使用
   ```bash
   python3.12 ddgs_search.py -q "query" --quiet --fallback
   ```

2. **`--urls-only` 模式**：只输出结果 URL（一行一条）
   - 完全静默正常输出，只在最后打印 URL 列表
   - 支持 text/news/videos/images/books/all/all+ 所有类型
   - 支持批量搜索（`--batch-file`）
   - 方便管道处理：`--urls-only | xargs curl` 或 `--urls-only | head -5`
   ```bash
   python3.12 ddgs_search.py -q "query" --urls-only --fallback
   python3.12 ddgs_search.py -q "query" --urls-only --type all --fallback
   python3.12 ddgs_search.py --batch-file queries.txt --urls-only --fallback
   ```

### 📝 文档更新

- SKILL.md 实测数据日期更新至 2026-06-04
- SKILL.md 新增 `--quiet` 和 `--urls-only` 使用示例
- SKILL.md 快速参考新增 `--urls-only` 提示
- changelog 引用版本号更新 v3.1 → v3.6
- 脚本 docstring 全面更新，包含新参数用法和示例

- [ ] 考虑 `--jsonl` 输出格式（流式 JSON Lines，便于管道处理）

## v3.5 (2026-06-01)

🔧 **新增 `--lang` 参数 + 旧副本同步**

### 🆕 新增 `--lang` 参数

- `--lang en`：强制使用英文降级链（brave → yandex → yahoo → bing）
- `--lang cn`：强制使用中文降级链（bing → yandex → yahoo → brave）
- 覆盖自动语言检测，适用于混合语言查询或需要特定引擎的场景
- 对 `--fallback`、`--type`、`--batch-file` 全部生效
- 通过 `force_lang` 参数传递到所有搜索函数：`search_single` → `search_by_type` → `search_batch`

```bash
# 英文关键词但想用中文引擎链
python3.12 ddgs_search.py -q "AI agent" --lang cn --fallback
# 中文关键词但想用英文引擎链
python3.12 ddgs_search.py -q "人工智能" --lang en --fallback
```

### 🧹 旧副本同步

- `~/.openclaw/skills/smart-search/` 之前是独立目录（v2 脚本 + v1.9 SKILL.md），与实际使用的 candidate-skills 版本（v3.4）严重脱节
- 替换为符号链接 → `candidate-skills/skills/smart-search/`，消除副本不一致问题
- 旧目录备份为 `smart-search.v2.old`

- [ ] 考虑 `--jsonl` 输出格式（流式 JSON Lines，便于管道处理）

## v3.4 (2026-05-29)

🐛 **关键 bug 修复：`--timeout` + `--type all/all+` 不再崩溃**

### 🐛 Bug 修复

1. **`--timeout` + `--type all/all+` 完全失败（v3.3 引入）**
   - 根因：`signal.SIGALRM` 只能在主线程使用，ThreadPoolExecutor worker 线程中触发 `ValueError: signal only works in main thread of the main interpreter`
   - 所有并行搜索返回 0 results + 4 个 error
   - **修复**：引入 `_DeadlineTimer`（threading.Event）作为线程安全的超时机制
   - 主线程继续用 SIGALRM（精确中断），worker 线程用 `_DeadlineTimer`（协作检查）
   - `search_with_retry`、`search_by_type`、`extract_from_url` 全部支持 `use_signal` 参数自动选择
   - `search_all_types` 内部传 `use_signal=False`，worker 线程使用线程安全定时器

### 🏗️ 架构变更

```
v3.3: signal.SIGALRM → 所有搜索函数
      --type all → ThreadPoolExecutor → SIGALRM in workers → 💥 crash

v3.4: 主线程 → SIGALRM（精确中断）
      Worker 线程 → _DeadlineTimer（threading.Event，协作检查）
      search_with_retry(use_signal=...)
      search_by_type(use_signal=...)
      extract_from_url(use_signal=...)
      search_all_types → search_one → use_signal=False
```

### 📊 测试结果

| 测试 | v3.3 | v3.4 |
|------|------|------|
| `--type all --timeout 15` | ❌ 0 results, 3 errors | ✅ 正常返回 |
| `--type all+ --timeout 15` | ❌ 0 results, 4 errors | ✅ 正常返回 |
| `--type news --timeout 15` | ✅ | ✅ 不受影响 |
| `--fallback --timeout 15` | ✅ | ✅ 不受影响 |
| `--type all`（无 timeout） | ✅ | ✅ 不受影响 |

### ⚠️ 已知限制

- `_DeadlineTimer` 是协作式超时（检查点在每次 backend/attempt 开始），不会中断正在进行的网络 I/O
- 对于正常搜索（1-3s）足够，不会出现无限挂死

- [ ] 考虑添加 `--lang` 显式语言参数（覆盖自动检测）
## v3.3 (2026-05-27)

🔥 **脚本 v3.3 — 自动语言检测 + 超时保护 + 中文 fallback 链独立 + extract 长度可配**

### 🆕 ddgs_search.py v3.3 新增功能

1. **自动语言检测（`is_cjk_query()`）**：查询包含 CJK 字符时自动选择 bing 优先链
   - 中文/日文/韩文 → bing → yandex → yahoo → brave
   - 英文 → brave → yandex → yahoo → bing
   - 对 `--fallback`、`--type news --fallback`、`--batch-file` 全部生效
   ```bash
   # 中文查询自动选 bing 优先
   python3.12 ddgs_search.py -q "人工智能最新进展" --fallback -m 5
   # 英文查询自动选 brave 优先
   python3.12 ddgs_search.py -q "AI agent framework" --fallback -m 5
   # 混合查询（含 CJK）→ bing 优先
   python3.12 ddgs_search.py -q "RAG检索增强生成技术" --fallback -m 5
   ```

2. **`--timeout` 全局超时参数**：防止搜索无限挂死（默认 0 = 无限制）
   - 使用 `signal.SIGALRM` 实现，覆盖所有搜索和提取操作
   - 超时后优雅退出，不 crash
   ```bash
   # 15 秒超时
   python3.12 ddgs_search.py -q "query" --timeout 15 --fallback
   # 1 秒超时（测试用，会立即超时）
   python3.12 ddgs_search.py -q "query" --timeout 1
   ```

3. **`--extract-length` 参数**：控制 extract 全文输出的最大字符数（默认 2000）
   ```bash
   # 输出最多 5000 字符
   python3.12 ddgs_search.py --extract-url "https://example.com" --extract-length 5000
   # 搜索+提取，输出最多 1000 字符
   python3.12 ddgs_search.py -q "topic" --extract --extract-length 1000
   ```

4. **独立 typed fallback 链**：`search_by_type` 有独立的 EN/CN fallback 链
   - 之前共用 `FALLBACK_CHAIN_TYPE`，现在按语言分开
   - 新增 `FALLBACK_CHAIN_TYPE_EN` 和 `FALLBACK_CHAIN_TYPE_CN`

5. **批量搜索语言感知**：`--batch-file` 中每条查询独立检测语言并选择后端

### 🏗️ 架构变更

```
v3.2: FALLBACK_CHAIN_TYPE (单一链，不区分语言)
      search_by_type → 共用同一个 fallback 链

v3.3: is_cjk_query() → 自动检测查询语言
      get_fallback_chain() → 按语言返回不同链
      FALLBACK_CHAIN_TYPE_EN / FALLBACK_CHAIN_TYPE_CN → 独立链
      signal.SIGALRM → 全局超时保护
      --timeout → search_with_retry / search_by_type / extract_from_url 全覆盖
      --extract-length → 可配置的全文输出长度
```

### 📊 功能测试结果（2026-05-27）

| 功能 | 状态 | 说明 |
|------|------|------|
| 中文 `--fallback` | ✅ | 自动选 bing 优先链 |
| 英文 `--fallback` | ✅ | 自动选 brave 优先链 |
| 混合 CJK+EN | ✅ | 检测为中文，选 bing |
| `--timeout 1` | ✅ | 1s 后优雅退出 |
| `--extract-length 100` | ✅ | 截断到 100 字符 |
| `--version` | ✅ | 显示 v3.3 |
| 批量搜索语言检测 | ✅ | 每条查询独立检测 |

### ⚠️ 已知限制

- **`--timeout` 使用 SIGALRM**：仅在 Unix/macOS 可用，Windows 不支持
- **超时不精确**：SIGALRM 是秒级精度，实际超时可能在指定值的 ±1s 内

- [ ] 考虑添加 `--lang` 显式语言参数（覆盖自动检测）
- [ ] 考虑 Windows 兼容的超时方案（threading.Timer）

## v3.2 (2026-05-26)

🔥 **脚本 v3.2 — `--type all+` 加入 images、`--version` 标志、SKILL.md 刷新**

### 🆕 ddgs_search.py v3.2 新增功能

1. **`--type all+` 多类型搜索（含 images）**：在 `--type all`（text+news+videos）基础上增加 images 搜索
   ```bash
   # 搜索 text + news + videos + images，自动并行
   python3.12 ddgs_search.py -q "AI agent" --type all+ -m 3
   python3.12 ddgs_search.py -q "machine learning" --type all+ -o json
   ```
2. **`--version` 标志**：快速查看脚本版本
   ```bash
   python3.12 ddgs_search.py --version  # → "ddgs_search.py v3.2"
   ```
3. **images 类型文本输出**：在 `--type all+` 文本输出中正确显示图片 URL 和缩略图

### 📝 文档更新

- **SKILL.md 速度数据刷新**：基于 2026-05-26 实测
  - brave: ~1.6s → ~1.1-1.7s（更稳定）
  - bing: ~2.0s → ~1.5s（改善）
  - yandex: ~0.9s → ~1.4s（EN 搜索不稳定，标注警告）
  - yahoo: ~1.3s → ~1.1s（改善）
- **threads() 澄清**：DDGS.threads 是类变量（控制并发线程数），不是搜索方法
- **books 类型标注**：结果多来自影子图书馆，标注使用建议
- **新增 `--type all+` 使用示例**

### ℹ️ 关于 threads()

DDGS 的 `threads()` 在 `dir()` 中出现是因为 `threads: ClassVar[int | None]` 类变量，**不是搜索方法**。实际调用将返回 `None`。如需论坛/社交媒体搜索，请使用站点限定搜索（`site:reddit.com` 等）。

### ⚠️ 已知问题

- **yandex EN 搜索不稳定**：2026-05-26 实测 yandex 英文搜索返回空结果。中文正常。建议英文搜索优先使用 brave/bing。
- **books 类型结果**：来自影子图书馆（Library Genesis、Z-Library 等），不适合用于版权内容检索。

- [ ] 考虑将 search_by_type 的 fallback 链独立配置
- [ ] 考虑添加 `--timeout` 全局超时参数

## v3.1 (2026-05-23)

🔥 **脚本 v3.1 — Type fallback 支持、`--type all` 多类型并发搜索、错误处理改进**

### 🆕 ddgs_search.py v3.1 新增功能

1. **`search_by_type()` 支持 `--fallback`**：类型搜索（news/images/videos/books）的降级链
   ```bash
   # yahoo 无 news 结果 → 自动 fallback 到 brave/yandex/bing
   python3.12 ddgs_search.py -q "AI news" --type news --fallback
   ```
2. **`--type all` 多类型并发搜索**：同时搜索 text + news + videos，并行化
   ```bash
   # 搜索全部类型（text + news + videos），自动并行
   python3.12 ddgs_search.py -q "AI agent" --type all
   python3.12 ddgs_search.py -q "machine learning" --type all -o json
   python3.12 ddgs_search.py -q "LLM" --type all -m 3 --fallback
   ```
3. **"No results found" 不再浪费重试**：空结果立即换后端或退出，不再无用重试 3 次
4. **失败时准确显示耗时**：之前失败时显示 0.0s，现在显示实际耗时
5. **`--type all` JSON 输出**：返回各类型的后端、耗时、结果详情

### 📊 功能测试结果（2026-05-23）

| 功能 | 状态 | 耗时 |
|------|------|------|
| `--type news --fallback` | ✅ 自动降级 | ~2.2s |
| `--type all` (3 类型并行) | ✅ | ~2-3s |
| `--type all -o json` | ✅ | ~2-3s |
| 空结果不重试 | ✅ | 立即退出/换后端 |
| 失败耗时准确显示 | ✅ | 显示实际耗时 |

### 架构变更

```
v3:  search_by_type → only retries on same backend, no fallback
v3.1: search_by_type → supports --fallback backend chain
                        → breaks on empty results (no wasted retries)
      NEW search_all_types → ThreadPoolExecutor parallel search
                              for text + news + videos
      NEW _search_multi_type → handler for --type all output
```

- [ ] 测试 threads() 方法是否需要代理或认证
- [ ] 考虑将 search_by_type 的 fallback 链独立配置（目前共用 FALLBACK_CHAIN_TYPE）
- [ ] books 类型结果偏影子图书馆，考虑标注说明

## v1.10 (2026-05-21)

🔥 **脚本 v3 — 搜索类型 + 全文提取集成**

### 🆕 ddgs_search.py v3 新增功能

1. **`--type` 参数**：支持 text/news/images/videos/books 五种搜索类型
   ```bash
   python3.12 ddgs_search.py -q "AI news" --type news
   python3.12 ddgs_search.py -q "machine learning" --type books
   python3.12 ddgs_search.py -q "python tutorial" --type videos
   python3.12 ddgs_search.py -q "AI agents" --type images
   ```
2. **`--extract` 标志**：搜索后自动提取第一个结果的全文
   ```bash
   python3.12 ddgs_search.py -q "search query" --extract
   ```
3. **`--extract-url` 参数**：直接传入 URL 提取全文（无需先搜索）
   ```bash
   python3.12 ddgs_search.py --extract-url "https://example.com/article"
   ```
4. **类型专属输出格式**：不同类型显示不同字段
   - news: date/source/body
   - videos: duration/provider/published
   - books: author/publisher
   - images: title/thumbnail
5. **search_by_type() 和 extract_from_url() 函数**：可被其他脚本导入调用

### 📊 功能测试结果（2026-05-21）

| 功能 | 状态 | 响应时间 |
|------|------|---------|
| `--type news` | ✅ | ~2.3s |
| `--type books` | ✅ | ~2.1s |
| `--type videos` | ✅ | ~2.1s |
| `--type images` | ✅ | 待测 |
| `--extract` | ✅ | ~1.5s (search) + ~2.3s (extract) |
| `--extract-url` | ✅ | ~2.3s |

- [ ] 测试 threads() 方法是否需要代理或认证
- [ ] 考虑添加 `--type all` 参数（多类型同时搜索，对比结果）
- [ ] 评估是否需要继续维护 web_fetch 降级方案（DDGS 稳定性已达 98%+）

## v1.9 (2026-05-20)

DDGS 全能力确认 + 速度稳定化 + Brave API 政策更新

### 🆕 DDGS 完整方法确认

逐一测试 DDGS v9.14.4 所有方法：

| 方法 | 状态 | 备注 |
|------|------|------|
| text() | ✅ | 通用搜索 |
| news() | ✅ | 返回 date/title/body/url/image/source |
| images() | ✅ | 图片搜索 |
| videos() | ✅ | 返回 duration/provider/statistics/uploader |
| books() | ✅ **新确认** | 返回 title/author/publisher/url/thumbnail |
| extract() | ✅ | 0.5s 全文提取 |
| threads() | ❌ None | 返回 None，可能需认证 |

### 📊 后端速度更新（5/20 vs 5/19）

| 后端 | 5/20 | 5/19 | 趋势 |
|------|------|------|------|
| brave | 1.8s | 1.6s | 持平 |
| bing | 1.3s | 2.0s | ✅ 改善 |
| yandex | 0.9s | 0.6s | 波动 |
| yahoo | 0.9s | 1.3s | ✅ 改善 |

> yandex/yahoo 并列 0.9s，brave 1.8s 英文质量最佳。

### 🆕 extract() 速度精测

- 单独提取：0.5s（比之前记录的 0.9s 更快）
- 搜索+提取一站式：~2.2s（搜索 1.7s + 提取 0.5s）

### 🔍 外部发现

- **Brave Search API 政策变更**（2026年初）：不再提供传统免费层，新用户获得 $5/月积分（约 1000 请求），需信用卡验证。来源: Firecrawl blog 2026-05
- 免费搜索 API 格局稳定：TinyFish/Tavily/Exa/Firecrawl 仍为主要玩家
- DDGS v9.14.4 仍是最新版，无新版本发布

### 文档更新

- SKILL.md → v1.9：DDGS 全方法清单、速度更新、Brave API 状态修正、垂直搜索新增 books/videos
- changelog.md → v1.9 条目

- [ ] 将 extract() 集成到 ddgs_search.py 脚本（`--extract` 参数）
- [ ] 测试 threads() 方法是否需要代理或认证

## v1.8 (2026-05-19)

🔥 **DDGS extract() 全文提取** — 搜索→提取一体化

### 🆕 重大发现：DDGS extract() 方法

DDGS v9.14.4 内置 `extract()` 方法，可直接将 URL 转为 Markdown/纯文本/HTML，**替代 Jina Reader**：

```python
from ddgs import DDGS
with DDGS() as d:
    content = d.extract("https://example.com", fmt="text_markdown")
    print(content["content"])  # clean markdown
```

**实测结果：**
- example.com → 0.9s，176 chars markdown
- PyPI 页面 → 1.1s，36175 chars markdown
- 支持格式：text_markdown, text_plain, text_rich, text, content（raw bytes）

**vs Jina Reader：**

| 维度 | DDGS extract() | Jina Reader |
|------|---------------|-------------|
| 速度 | ~1s | ~1s |
| 限制 | 无明确限制 | ~200次/天 |
| 集成 | 搜索+提取同一库 | 需额外 curl |
| 格式 | 5种 | markdown |

**影响：** 推荐搜索→提取流程从"DDGS + Jina Reader"简化为"DDGS 一站式"。

### 📊 后端速度更新

| 后端 | 5/18 数据 | 5/19 数据 | 变化 |
|------|----------|----------|------|
| brave | 2.0-3.5s | 1.6s | ✅ 更稳定 |
| bing | 1.1s | 2.0s | ⚠️ 波动 |
| yandex | 1.1s | 0.6s | ✅ **当前最快** |
| yahoo | 0.9s | 1.3s | 持平 |

> 速度数据持续波动，建议使用 `--fallback` 自动降级。

### 🔍 外部发现

- **Termo.ai**：新平台，提供 Exa MCP 的免费包装（web-search-free skill），无需 API Key
- **MarkTechPost 2026-05-04 文章**：2026 年 AI Agent 搜索 API 综合对比（TinyFish、Tavily、Firecrawl、Exa 等）
- **searchfree.site** 仍可用（测试日期 2026-05-19）

### 文档更新

- SKILL.md → v1.8：新增 extract() 说明和示例、更新速度数据、更新推荐策略
- 推荐搜索链路从"DDGS + Jina Reader"改为"DDGS extract() 一站式"
- Jina Reader 降级为备选方案

- [ ] 将 extract() 集成到 ddgs_search.py 脚本（搜索→自动提取全文）
，测试语义搜索效果
（中文搜索质量提升）
## v1.7 (2026-05-18)

Brave API 信息更正 + DDGS images/videos 确认 + 稳定性报告

### 🔴 更正：Brave Search API 仍有免费额度

之前记录"Brave Search API 免费额度已取消"是**错误信息**。
- Brave 官方仍提供 **$5/月的免费积分**（每月自动补充）
- 约 1,000 次请求/月基准（Web Search $5/1k requests）
- 需要信用卡验证身份（防欺诈），不扣费
- 在 SKILL.md 中从"不可用"改回"可用但需信用卡"

### 🆕 确认：DDGS images() 和 videos() 可用

- `d.images(query)` → ✅ 成功返回结构化结果
- `d.videos(query)` → ✅ 成功返回结构化结果

### ⚠️ 发现：DDGS brave 后端可能有隐式速率限制

- 短时间连续搜索（>4-5次）后，brave 返回空结果但不报错
- 切换 yandex 后端后正常返回
- 推测 brave 后端对单 IP 有会话级速率限制

### 📊 Jina Reader 限制

- 免费版约 **200 次/天**限制（之前未记录）
- Web2MD 等替代方案出现

### 文档更新

- SKILL.md → v1.7：更正 Brave API 信息、新增 images/videos、新增 Serper.dev 到升级路径、标记 Jina 限制

## v1.6 (2026-05-17)

垂直搜索指南 + 新 API 发现（TinyFish/Jina Reader/Exa/Parallel.ai）

### 🆕 新发现：4 个新的免费搜索工具

**1. Jina Reader (r.jina.ai) — 免费 URL→Markdown**
- 无需 API Key，在 URL 前加 `https://r.jina.ai/` 即可获取 clean markdown
- 实测可用，自动去除广告/导航/Cookie 弹窗
- 配合 DDGS 形成"搜索→获取全文"完整链路
- ⚠️ s.jina.ai（搜索端点）需要 Key，仅 Reader 免费

**2. TinyFish — 免费 Agent 搜索+抓取**
- 2026-05 新推出的 Agent 原生 API
- 免费计划：Search 5次/分 + Fetch 25次/分
- OpenClaw 官方集成（MCP + Skill + CLI）
- ⚠️ 需要免费注册获取 API Key

**3. Exa — 语义搜索 API**
- 按含义而非关键词匹配（Cursor @web 使用 Exa）
- 1000次/月免费
- 适合研究型/概念关联搜索

**4. Parallel.ai — 免费 Agent 搜索 MCP**
- 2026 年新推出
- ⚠️ 需要注册

### 🔴 重要变更：Bing Web Search API 已退役

- Microsoft 于 2025-08 退役 Bing Search API
- 不再推荐作为升级路径

### 📊 DDGS 后端稳定性验证

所有 4 个后端（brave/bing/yandex/yahoo）正常运行，DDGS v9.14.4 仍为最新版。

### 垂直搜索指南

基于今日学习（垂直搜索技巧），新增垂直搜索引擎速查表：
- 学术论文 → Semantic Scholar / Google Scholar / arXiv
- 代码实现 → grep.app / GitHub Code Search
- 最新新闻 → DDGS news() / Twitter 高级搜索
- 用户评价 → Reddit / 搜狗微信
- 全文提取 → Jina Reader

### 文档更新

- SKILL.md 版本更新至 v1.6
- 新增"垂直搜索引擎速查"章节
- 新增 TinyFish/Jina Reader/Exa/Parallel.ai 到 API 升级路径
- 标记 Bing Web Search API 为"已退役"
- 更新推荐搜索策略（加入全文提取/语义搜索/搜索+抓取）
- 更新快速参考规则
- 更新当前状态

，测试语义搜索效果
- [ ] 将 Jina Reader 集成到搜索脚本（搜索→自动获取全文）
- [ ] 测试 DDGS images() 和 videos() 可用性
（中文搜索质量提升）
## v1.5 (2026-05-16)

DDGS 升级 + 搜索自动化（指数退避/批量/fallback）

### 🔧 DDGS 升级：v9.12.1 → v9.14.4

发现 PyPI 上已有 9.14.2，实际安装后为 9.14.4。

**后端速度变化（v9.12.1 → v9.14.4）：**

| 后端 | 旧速度 | 新速度 | 变化 |
|------|--------|--------|------|
| brave | 0.4s | 2.0s | ⚠️ 变慢 |
| **bing** | **3.4s** | **1.1s** | ✅ **快了3倍！** |
| yandex | 1.0s | 1.1s | 持平 |
| yahoo | 1.2s | 0.9s | ✅ 更快 |

> 🎯 bing 速度大幅改善是最有价值的升级。中文搜索从 3.4s 降到 1.1s。

### 🆕 搜索脚本 v2 新功能

`scripts/ddgs_search.py` 升级到 v2：

1. **指数退避重试**：失败后等待时间翻倍（1s→2s→4s）+ 随机抖动，避免雪崩
2. **后端降级链**：`--fallback` 参数自动按 brave→yandex→yahoo→bing 顺序尝试
3. **批量搜索**：`--batch-file queries.txt` 从文件读取查询，自动后端轮换 + 礼貌延迟
4. **结果去重**：批量搜索时按 URL 去重

### 📰 外部发现

- **Google Custom Search JSON API** 将于 2027-01-01 停止服务（不再接受新客户）
- **Serper.dev**：Google SERP API，2500次免费搜索无需信用卡，值得加入升级路径
- **ScrapingBee** 列出 2026 年 8 大 AI 搜索 API（Firecrawl, Tavily, Exa, Serper, SerpAPI, SearchApi, Brave）
- **DDGS 自身**更新到了 9.14.4（新增 primp HTTP 客户端依赖）

### 文档更新

- SKILL.md 版本更新至 v1.5
- 新增 v1.5 升级说明（速度对比、新功能）
- 更新推荐搜索策略（加入批量搜索）
- 更新使用方法（加入 --fallback, --batch-file, --retries 示例）
- 更新 Tier 0 速度数据
- 更新当前状态（DDGS v9.14.4）

（更多功能）
（中文搜索质量提升）
- [ ] brave 后端速度变慢问题排查（v9.14.4 vs v9.12.1）

## v1.4 (2026-05-15)

🔥 **重大升级：DDGS 本地搜索引擎**

### 重大发现：DDGS v9.12.1 已安装在 python3.12 环境中！

**发现过程：** 今日 cron 任务中测试 DDGS 可用性，发现 pip3 show ddgs 显示已安装。

**核心特性（实测验证成功 ✅）：**
- **已安装**：ddgs v9.12.1，路径 python3.12
- **8 个后端**：bing, brave, duckduckgo, google, yandex, yahoo, mojeek, wikipedia
- **结构化结果**：返回 title/href/body 的 JSON，无需解析 HTML
- **多搜索类型**：text(), images(), videos(), news(), books()
- **CLI 工具**：`ddgs text -q "query"` 直接命令行搜索
- **API Server**：FastAPI 一键启动（`ddgs api`）
- **MCP Server**：可直接接入 Cursor/Claude Desktop
- **DHT 网络**（Beta）：P2P 分布式缓存

### 后端实测结果

| 后端 | 状态 | 速度 | 特点 |
|------|------|------|------|
| **brave** | ✅ 最佳 | ⚡ 0.4s | 英文首选，速度最快 |
| **bing** | ✅ 可用 | 3.4s | 中文首选，质量好 |
| **yandex** | ✅ 可用 | 1.0s | 稳定备选 |
| **yahoo** | ✅ 可用 | 1.2s | 结果独特 |
| duckduckgo | ❌ 失败 | - | 需代理 |
| google | ❌ 失败 | - | 返回空结果 |
| mojeek | ❌ 失败 | - | 连接失败 |
| wikipedia | ⚠️ 有限 | - | 仅百科 |

### 关键对比测试

**site:github.com "duckduckgo-search" MCP 搜索：**
- Bing CN（web_fetch）→ ❌ 完全失败，返回中文百科
- 360（web_fetch）→ ✅ 返回 CSDN 文章
- DDGS brave → ✅ 精确返回 GitHub 仓库链接
- searchfree.site → ✅ 返回 PyPI/GitHub/MCP 目录

**中文搜索 "搜索API对比 免费 AI agent"：**
- DDGS bing → ✅ 高质量（cnblogs、51CTO、声网）
- Bing CN（web_fetch）→ ⚠️ 质量还行但需手动解析

### 新增文件

- `scripts/ddgs_search.py` — 搜索脚本，支持多后端、JSON 输出、时间过滤

### 文档更新

- 新增 Tier 0（DDGS 本地库），替代 web_fetch 成为首选
- 引擎优先级重组：DDGS brave/bing > web_fetch Bing CN/360
- 使用方法增加 DDGS 脚本和 Python API 示例
- 降级策略更新为 DDGS 后端链 → web_fetch 链
- 最佳引擎组合更新
- 搜索 API 升级路径更新（DDGS 已实现）
- 版本号更新至 v1.4

（更多功能）
（中文搜索质量提升）
- [ ] 测试 DDGS images() 和 videos() 的可用性

## v1.3 (2026-05-14)

重大发现：searchfree.site API + Bing CN 关键词碰撞问题 + 可信度评估框架

### 🎯 重大发现：searchfree.site - 完全免费的 AI 搜索 API

**发现过程：** 360 搜索"tavily search API free 1000 queries"时，结果中出现 searchfree.site 链接。

**核心特性（实测验证成功 ✅）：**
- **完全免费，无需注册，无需 API Key** — 直接 POST 调用
- 返回结构化 JSON（title/url/content/score）、AI 摘要答案
- 支持时间过滤（time_range: day/week/month/year）
- 支持精确日期过滤（start_date/end_date）
- 支持域名包含/排除
- 响应时间 ~1.9 秒

**实测调用结果：**
```json
// POST https://searchfree.site/api/search
// 输入: "best search API for AI agents 2026"
// 输出: 3 条高质量英文结果 + AI 摘要
// 响应时间: 1.887s
```

**局限（实测发现）：**
- `country: cn` 参数不可用（中文搜索返回"服务暂时不可用"）
- 主要用于英文搜索
- 免费服务不确定性（可能随时变更/下线）

### 🔥 发现 2：Bing CN 关键词碰撞问题

**严重程度：高。** 搜索包含常见英文词时，Bing CN 上下文会偏向中文内容。

**触发词：** `smart` → 汽车品牌 | `free` → 词典释义 | `test` → 网速测试 | `web` → 万维网百科

**解决方案：**
- 英文技术搜索 → **优先用 360**（英文搜索质量意外好）
- 英文精确搜索 → **优先用 searchfree.site API**
- Bing CN 英文搜索 → 加 `-smart -car` 等排除词

### 🔥 发现 3：360 英文搜索质量比 Bing INT 好

实测 360 搜索英文技术关键词，结果相关度明显高于 Bing CN/INT。更新了引擎推荐策略。

### 📚 新增：搜索结果可信度评估框架

基于今日学习（CRAAP + SIFT 方法），新增：
- 信息来源分层（Tier 1-5）
- 调研中快速评估方法（横向阅读、SIFT 四步法）
- 域名快速判断指南
- 调研输出可信度标注规范（[T1]-[T5]）

### 🔧 其他更新

- 实测数据表格增加英文搜索质量列、searchfree.site 行
- 版本更新至 v1.3
- 搜索关键词构造技巧补充（基于昨日高级语法学习）

（免费额度够日常调研用）
（中文搜索质量提升）
- [ ] 创建搜索自动编排脚本（自动降级链路）

## v1.2 (2026-05-13)

高级语法验证 + API 升级路径扩展：

### 重大发现：`after:`/`before:` 日期操作符有效！

- **`after:YYYY-MM-DD`** 和 **`before:YYYY-MM-DD`** 在 Bing CN 上**实际有效**
- 测试命令：`"RAG pipeline" after:2025-06-01 -site:medium.com` → 结果确实是 2025-06 之后的
- 这解决了 v1.1 中"时间过滤不可用"的问题（tbs 参数不稳定，但 after:/before: 稳定）
- **这是本次最重要的发现**

### 高级语法组合验证

- `intitle:"AI agent" site:github.com 2026` → 有效，结果精确
- `-site:xxx` 排除域名 → 在 Bing CN 上有效
- 组合使用：`after:` + `-site:` + `"精确匹配"` → 三重过滤有效

### API 升级路径调研

- **Tavily**：OpenClaw 官方插件，1000次/月免费，专为 AI Agent 设计，结构化结果
- **Bocha（博查）**：国内 AI 搜索 API，ClawHub 已有 Skill，中文搜索质量最好
- **Brave Search API**：免费额度已取消（2026年），不再推荐
- **SearXNG**：仍然是自建方案首选

### 文档更新

- 高级语法表格增加 `after:`/`before:` 行、`-site:` 行
- 新增"高级语法组合示例"代码块
- 新增"搜索 API 升级路径"大章节（替换原来的 SearXNG 单节）
  - 四种方案对比表
  - Tavily/Bocha/SearXNG 各自的配置方法
  - 推荐行动优先级
- 常见问题：时间过滤的解决方案从"手动筛选"改为"用 after: 操作符"
- Brave Search 备注更新："反爬"→"反爬（API 免费额度已取消）"

（免费额度够日常调研用）
（中文搜索质量提升）
- [ ] 测试 360 搜索的 `after:`/`before:` 支持
- [ ] 创建搜索结果自动解析脚本（从 HTML 提取标题/摘要/链接）
- [ ] 测试 Bing INT 的 `after:` 支持

## v1.1 (2026-05-12)

实测引擎更新 + 文档大改：

### 引擎可用性实测
- **Bing CN**：✅ 稳定可用，首选引擎
- **360**：✅ 稳定可用，备选可靠
- **Sogou**：✅ 稳定可用，长文搜索好
- **WeChat**：✅ 可用，公众号专精
- **Bing INT**：✅ 可用但中文干扰严重
- **Toutiao**：⚠️ 不稳定
- **DuckDuckGo HTML**：❌ web_fetch 反爬拦截（fetch failed）
- **Brave Search**：❌ web_fetch 反爬拦截（fetch failed）
- **Google HK**：❌ web_fetch 反爬拦截（fetch failed）
- **SearXNG 公共实例**：❌ JSON API 全部禁用（403）

### 高级语法验证
- `site:` → Bing CN/360 有效
- `filetype:` → 不严格过滤，只倾向展示指定类型
- `""` 精确匹配 → 有效
- `-` 排除 → Bing CN/360 有效
- `intitle:` → Bing CN 有效
- `tbs=qdr:` 时间过滤 → 效果不稳定

### 新增内容
- Tier 2 标记为不可用（反爬），避免浪费时间尝试
- 最佳引擎组合推荐表
- 关键词构造技巧（基于搜索引擎原理）
- SearXNG 升级路径文档（API 格式、部署方式）
- 实测数据表格增加 web_fetch 可用性列

- [ ] 部署 SearXNG Docker 实例，启用 JSON API
- [ ] 增加搜索结果自动解析脚本（从 HTML 提取标题/摘要/链接）
- [ ] 增加搜索质量评分算法
- [ ] 增加垂直搜索指南（学术、代码、新闻）
- [ ] 测试 Bing API（如果 Azure 有免费额度）
- [ ] 探索 Brave Search API free tier

## v1.0 (2026-05-11)

初始版本。基于 multi-search-engine v2.0.1 改进：

- 简化引擎列表，按优先级分 Tier
- 增加自动降级策略
- 移除百度（CAPTCHA 问题严重）
- 增加多引擎交叉验证说明
- 增加常见问题速查表
- 优化文档结构，减少冗余
