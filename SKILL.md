---
name: "agnes-generator"
description: "使用 Agnes AI 生成图片和视频。支持文生图、图生图、文生视频、图生视频。自动从 .env 读取并轮换多个 API key，遇到限流或鉴权抖动时自动重试。当用户要求生成/制作图片或视频（如“帮我画一张…”“生成一段视频”“用 Agnes 生成…”）时使用此 skill。"
agent_created: true
---

# Agnes Generator Skill

基于 Agnes AI API 生成图片和视频。本 skill 已封装好可直接运行的命令行脚本，
普通 agent 只需按下文调用脚本即可，无需自己写请求代码。

## 何时使用

用户出现以下意图时触发：
- “生成一张图片 / 帮我画一张…”
- “生成 / 制作一段视频”
- “把这张图变成…（图生图）”、“让这张图动起来（图生视频）”
- 任何“用 Agnes 生成图片/视频”的请求

## 前置条件（agent 必读）

1. **运行环境**：Windows + Python 3。依赖 `requests`、`python-dotenv`
   （已安装。如缺失：`pip install requests python-dotenv`）。
2. **API Key**：读取 skill 根目录的 `.env` 文件中的 `AGNES_API_KEY`。
   - 已配置好（支持多个 key，用英文逗号分隔，脚本会自动轮换）。
   - 若未配置，提示用户：访问 https://agnes-ai.com 注册登录 → 控制台创建 API key
     → 写入 `.env` 的 `AGNES_API_KEY=...`。可参考 `.env.sample`。
3. **工作目录**：在 skill 根目录运行脚本即可（脚本会自动定位 `.env`，不受 cwd 影响）。

## 用法（agent 直接运行这些命令）

### 生成图片 `scripts/generate_image.py`

```bash
# 文生图（基础）
python scripts/generate_image.py "月球上的橘猫，星空背景，写实风格"

# 指定尺寸 / 数量 / 下载到本地目录
python scripts/generate_image.py "星空下的未来城市" --size 1792x1024 --n 2 --output ./output

# 图生图：传入参考图 URL
python scripts/generate_image.py "把场景改成赛博朋克雨夜，保留构图" --image https://xxx/in.png --output ./output
```

参数：
| 参数 | 说明 | 默认 |
|------|------|------|
| 第一个位置参数 | 提示词（必填） | — |
| `--size` | 尺寸，如 `1024x1024`、`1024x768`、`1792x1024` | `1024x1024` |
| `--n` | 单次生成数量 1-4 | `1` |
| `--image` | 参考图（图生图）。可填**公网 URL**，也可填**本地文件路径**或 `file://` 路径——本地图片会自动上传成临时公网 URL。多个用逗号分隔 | 无 |
| `--output` | 下载位置：可为**目录**或**具体文件路径**（如 `./output/panel1.png`）；不填则只返回 URL | 无 |
| `--name` | 自定义文件名（不含扩展名）；不填则用时间戳命名 | 时间戳 |

成功后脚本会打印 `图片 N: <url>`，agent 据此把结果给用户。

> **⚠️ 多张独立图片务必避免覆盖**：当需要分多次调用生成多张图片（如四格漫画）时，
> 每次调用都要给不同的输出名，否则会写到同名文件。推荐两种方式：
> ```bash
> # 方式 A：--output 直接指定不同文件名（推荐）
> python scripts/generate_image.py "第1格：垃圾围城" --output ./output/panel1.png
> python scripts/generate_image.py "第2格：焚烧厂"   --output ./output/panel2.png
> python scripts/generate_image.py "第3格：变废为宝" --output ./output/panel3.png
> python scripts/generate_image.py "第4格：清洁能源" --output ./output/panel4.png
>
> # 方式 B：--output 给目录 + --name 指定不同名字
> python scripts/generate_image.py "第1格：垃圾围城" --output ./output --name panel1
> ```
> 脚本本身也有保护：若目标文件已存在会自动追加 `_2`、`_3` 序号，**绝不覆盖**已有文件。
> 不指定 `--name` 时默认用时间戳，因此即使忘记命名，多次调用也不会互相覆盖。

### 生成视频 `scripts/generate_video.py`

视频是**异步任务**：脚本会自动创建任务 → 轮询状态 → 拿到视频 URL（通常 2-4 分钟）。

```bash
# 文生视频
python scripts/generate_video.py "猫咪在月球上跳舞，电影感"

# 指定分辨率 / 帧数 / 下载到本地
python scripts/generate_video.py "海浪拍打岩石，慢镜头" --width 1152 --height 768 --output output/video.mp4

# 图生视频：传入参考图 URL
python scripts/generate_video.py "让画面缓缓动起来，轻微镜头推移" --image https://xxx/in.png --output output/video.mp4
```

参数：
| 参数 | 说明 | 默认 |
|------|------|------|
| 第一个位置参数 | 提示词（必填） | — |
| `--width` / `--height` | 分辨率 | `1152` / `768` |
| `--frames` | 帧数，需满足 `8n+1` 且 ≤ 441 | 服务端默认 |
| `--image` | 参考图（图生视频）。可填**公网 URL**，也可填**本地文件路径**或 `file://` 路径（自动上传） | 无 |
| `--output` | 下载文件路径（不填则只返回 URL） | 无 |

成功后脚本会打印 `结果: <url 或本地路径>`。

### 本地图片处理（图生图 / 图生视频的重点）

Agnes 服务端**只能读取公网可访问的 URL**，无法读取本地文件或 `file://` 路径。
脚本已内置自动上传：`--image` 传本地路径时，会先把图片上传到临时图床
（首选 `uguu.se`，实测 Agnes 能可靠抓取；约保留 48 小时），再用得到的公网 URL 生成。

- agent **无需自己处理上传**，直接把本地路径丢给 `--image` 即可：
  ```bash
  python scripts/generate_image.py "把她的裙子改成白色，保留其他不变" --image "C:/path/to/photo.png" --output ./output/result.png
  ```
- 也可单独上传一张本地图片拿到公网 URL（调试或复用时用）：
  ```bash
  python scripts/uploader.py "C:/path/to/photo.png"
  # 输出: https://o.uguu.se/xxxx.png
  ```
- ⚠️ 临时图床上传的图片会过期，仅用于本次生成；不要当作长期存储。

## API 端点与关键事实（已实测验证）

| 项 | 值 |
|----|----|
| 基础 URL | `https://apihub.agnes-ai.com` |
| 图片生成 | `POST /v1/images/generations`（同步返回） |
| 视频创建 | `POST /v1/videos`（异步，返回 `task_id`） |
| 视频查询 | `GET /v1/videos/{task_id}`（轮询，`status` 为 `completed` 时取结果） |
| 认证 | `Authorization: Bearer <API_KEY>` |
| 图片模型 | `agnes-image-2.1-flash` |
| 视频模型 | `agnes-video-v2.0` |

**踩坑点（脚本已处理，agent 了解即可）：**
1. 图片的 `response_format` 必须放在 `extra_body` 内，放顶层会返回 **400**。
2. 图生图的参考图放在 `extra_body.image`（数组）；图生视频的参考图放在顶层 `image`。
3. 视频完成后，视频地址在响应的 **`remixed_from_video_id`** 字段（不是 `video_url`）。
4. 网关会**偶发返回 401**（即使 key 有效）。脚本把 401/403/429/5xx 都当作可重试错误：
   自动轮换 key + 指数退避重试（默认最多 `max(key数×3, 6)` 次），因此能稳定成功。

## 多 Key 轮换与重试

`scripts/agnes_client.py` 统一负责：
- 从 `.env` 读取 `AGNES_API_KEY`（逗号分隔的多个 key）。
- 每次遇到 401/403/429 时切换到下一个 key 并退避重试；5xx/超时也会重试。
- 全部尝试用尽才报错，并返回最后的错误信息。

## 文件结构

```
agnes-generator/
├── SKILL.md                       # 本文件
├── README.md                      # 详细使用说明
├── .env                           # API key 配置（不要提交到版本库）
├── .env.sample                    # 配置示例
├── scripts/
│   ├── agnes_client.py            # 共享客户端：key 轮换 + 重试 + 下载
│   ├── uploader.py                # 本地图片自动上传临时图床（图生图/图生视频用）
│   ├── generate_image.py          # 图片生成（文生图 / 图生图）
│   └── generate_video.py          # 视频生成（文生视频 / 图生视频）
└── references/
    ├── agnes-image-21-flash.md    # 图片模型官方 API 文档
    ├── agnes-video-v2.0.md        # 视频模型官方 API 文档
    └── api_reference.md           # 实测要点汇总
```

## 故障排除

| 现象 | 原因 / 处理 |
|------|------------|
| `未找到 API key` | 在 `.env` 配置 `AGNES_API_KEY`，参考 `.env.sample` |
| 反复 401 后成功 | 网关鉴权抖动，属正常现象，脚本会自动重试 |
| 已尝试 N 次仍失败（持续 401/403） | key 可能失效或权限不足，更换 `.env` 中的 key |
| 400 参数错误 | 检查尺寸/参数格式；图片 `response_format` 不能放顶层 |
| 视频轮询超时 | 任务仍在处理，脚本会打印 `task_id`，可稍后用它重新查询 |

## 注意事项

1. **API Key 安全**：不要把 `.env` 提交到版本控制。
2. **成本**：图片约 $0.003/张，视频按官方定价；注意调用量。
3. **内容政策**：遵守 Agnes AI 内容生成政策。

## 参考资源

- 官网：https://agnes-ai.com
- API 文档：https://agnes-ai.com/doc

---

**最后更新**：2026-06-02
**版本**：2.0.0（已实测验证图片/视频全流程，重构为共享客户端 + 健壮重试）
