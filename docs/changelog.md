# 更新日志

## 2026-06-02（夜间）

### 准备开源发布到 GitHub

- 完善 `README.md` 为可直接发布的 GitHub 版本：
  - 新增「让 AI Agent 自动安装」教程（发仓库地址即可）+ 手动安装步骤。
  - 新增「国内网络重要提示」：结果存于 Google 云存储、图床上传，国内大概率需代理（"魔法"）。
  - 详述本地图片上传图床机制与图床策略（uguu 首选 / tmpfiles 兜底）。
  - 新增两个使用示例：① 连贯输出四格漫画；② 图生图变装颜色后再图生视频。
- 新增 `.gitignore`：忽略 `.env`（含真实 Key）、生成的图片/视频、`__pycache__` 等。

## 2026-06-02（傍晚）

### 新增：图生图 / 图生视频支持本地图片（自动上传临时图床）

- 痛点：Agnes 服务端只能读取公网 URL，用户传本地文件或 `file://` 路径会失败。
- 方案：新增 `scripts/uploader.py`，`--image` 传本地路径/`file://` 时自动上传到临时图床
  并用得到的公网 URL 生成，agent 无需自己处理上传。
- 图床选择（实测）：
  - **uguu.se** 为首选——实测 Agnes 服务端可可靠抓取（约保留 48h）。
  - **tmpfiles.org** 实测 Agnes 抓取常失败（返回“下载图片失败”），仅作兜底。
  - 0x0.st 已停用、catbox 上传被本地网络拦截，未采用。
- 修复：`agnes_client.py` 与 `uploader.py` 都重置 stdout/stderr 为 UTF-8，原先两处重复
  包裹会导致 `I/O operation on closed file.`；改用幂等的 `reconfigure()` 解决。
- `uploader.py` 也可单独当 CLI 用：`python scripts/uploader.py "本地图片路径"` 打印公网 URL。
- 已实测：本地图片 → 自动上传 uguu → Agnes 图生图成功（返回 `i2i-general` 结果）。

## 2026-06-02（下午）

### 修复：多张图片保存被覆盖的问题

- 现象：分多次调用 `generate_image.py` 且都用同一 `--output` 目录时，每次都保存为
  `image_1.png`，导致前面的图片被覆盖（agent 生成四格漫画时第 2 格覆盖第 1 格）。
- 修复：
  - `--output` 现在既可是**目录**也可是**具体文件路径**（如 `./output/panel1.png`）。
  - 新增 `--name` 参数自定义文件名；不传时默认用**时间戳**命名，多次调用不再撞名。
  - 新增 `unique_path()`：目标文件已存在时自动追加 `_2`、`_3` 序号，**绝不覆盖**。
  - 视频下载同样接入 `unique_path`，避免覆盖。
- `SKILL.md` 增加“多张独立图片避免覆盖”的明确指引与示例命令。
- 已实测：分别用 `--name` 与文件路径方式生成多张图片，互不覆盖；同名重复运行自动生成 `_2`。

## 2026-06-02

### v2.0.0 — 整理优化并实测验证，可在普通 agent 上稳定运行

**新增**
- 新增共享客户端 `scripts/agnes_client.py`：统一负责 `.env` 加载、多 key 轮换、
  指数退避重试、文件下载（含 SSL 降级重试）。
- 图片支持**图生图**（`--image`，参考图写入 `extra_body.image`）。
- 视频支持**图生视频**（`--image`，参考图写入顶层 `image` 并设 `mode=ti2vid`）。

**修复（基于实测）**
- 图片 `response_format` 改放到 `extra_body` 内，修复顶层导致的 400 错误。
- 视频结果 URL 提取：实测视频地址在响应的 `remixed_from_video_id` 字段（非 `video_url`），
  改为多字段兜底提取，修复“任务完成却报未获取到 URL”的问题。
- 重试策略：网关会偶发返回 401（即使 key 有效），现将 401/403/429/5xx/超时统一视为
  可重试错误（轮换 key + 指数退避，默认最多 `max(key数×3, 6)` 次），解决视频生成
  因单次 401 直接失败的问题。
- `.env` 加载改为始终定位 skill 根目录，不再受运行 cwd 影响。

**优化**
- 重写 `generate_image.py` / `generate_video.py`，复用共享客户端，输出改为中文。
- 重写 `SKILL.md`：补全准确 API 事实与踩坑点，给出 agent 可直接执行的命令。
- 更新 `README.md`、`references/api_reference.md` 为实测验证后的内容。
- 删除冗余且含错误（顶层 `response_format`）的测试脚本 `simple_test.py`、`test_generate.py`。

**实测结果**
- 文生图：成功，正确返回并下载图片。
- 文生视频：成功，完整走通「创建任务 → 轮询 queued/in_progress → completed → 提取 URL → 下载」。
- 多 key 轮换 + 401 重试：实测触发并自动恢复成功。
