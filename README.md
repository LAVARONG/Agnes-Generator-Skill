# Agnes Generator Skill

> 一个基于 [Agnes AI](https://agnes-ai.com) 的 AI 图片 / 视频生成 Skill，专为 AI Agent（如 Cursor / WorkBuddy 等支持 Skills 的环境）设计，开箱即用。

支持**文生图、图生图、文生视频、图生视频**，内置多 API Key 自动轮换、健壮重试、本地图片自动上传，已实测可在普通 Agent 上稳定运行。

仓库地址：<https://github.com/LAVARONG/Agnes-Generator-Skill>

---

## ✨ 功能特性

- **图片生成**：文生图、图生图（`agnes-image-2.1-flash`）
- **视频生成**：文生视频、图生视频（`agnes-video-v2.0`，异步任务自动轮询）
- **本地图片直接用**：图生图/图生视频时 `--image` 可直接传本地文件，脚本自动上传成公网 URL
- **多 Key 轮换 + 健壮重试**：遇到 401/403/429/5xx/超时自动切换 Key 并指数退避重试
- **永不覆盖**：多次生成自动避免同名覆盖，支持自定义文件名
- **可选本地下载**：图片、视频均可下载到本地

---

## 🚀 安装

### 方式一：让 AI Agent 自动安装（推荐）

直接把下面这句话发给你的 AI Agent（Hermes / WorkBuddy 等）：

> 请帮我安装这个 skill：https://github.com/LAVARONG/Agnes-Generator-Skill
> 克隆到我的 skills 目录，并按 README 配置好 .env

Agent 会自动完成克隆、放置到 skills 目录、安装依赖、引导你填入 API Key，无需手动操作。

### 方式二：手动安装

```bash
# 1. 克隆到你的 skills 目录（以 WorkBuddy 为例）
cd ~/.workbuddy/skills        # Windows: cd %USERPROFILE%\.workbuddy\skills
git clone https://github.com/LAVARONG/Agnes-Generator-Skill.git agnes-generator
cd agnes-generator

# 2. 安装依赖
pip install requests python-dotenv

# 3. 配置 API Key（见下一节）
copy .env.sample .env         # Windows
# cp .env.sample .env         # macOS / Linux
```

> 环境要求：Python 3.8+（已在 Python 3.13 + Windows 10 实测）。

---

## 🔑 配置 API Key

复制 `.env.sample` 为 `.env`，填入你的 Key（多个用英文逗号分隔，脚本会自动轮换）：

```env
AGNES_API_KEY=你的key1,你的key2
AGNES_BASE_URL=https://apihub.agnes-ai.com
AGNES_TIMEOUT=120
```

获取 Key：访问 <https://agnes-ai.com> 注册登录后，在控制台创建 API Key。

> ⚠️ 不要把 `.env` 提交到 GitHub（仓库已通过 `.gitignore` 忽略，请勿手动添加）。

---

## 🌏 国内网络重要提示（务必阅读）

- **生成结果存放在 Google Cloud Storage**（`storage.googleapis.com`），国内网络通常**无法直接访问/下载**。
- **本地图片上传图床**（`uguu.se` 等）在国内也可能不稳定。
- 因此，在中国大陆环境使用本 Skill（尤其是 `--output` 下载、图生图/图生视频）时，
  **大概率需要科学上网**，否则会出现下载超时、上传失败等问题。
- 如果只需要拿到结果 URL（不本地下载），且不使用本地图片，部分情况下可不依赖代理，
  但仍建议在可访问 Google 服务的网络环境下使用以获得稳定体验。

---

## 🖼️ 本地图片如何被使用（图生图 / 图生视频）

Agnes 服务端**只能读取公网 URL**，读不到你电脑上的本地文件或 `file://` 路径。
本 Skill 已内置自动上传：`--image` 传本地路径时，会先把图片上传到临时图床，再用得到的公网 URL 生成。

- **图床策略**：首选 `uguu.se`（实测 Agnes 服务端可可靠抓取，约保留 48 小时）；
  `tmpfiles.org` 作兜底（实测 Agnes 抓取常失败，仅在 uguu 不可用时尝试）。
- **临时性**：上传的图片会过期，仅用于本次生成，请勿当长期存储。
- 也可单独上传一张本地图片拿公网 URL：

```bash
python scripts/uploader.py "C:/path/to/photo.png"
# 输出: https://o.uguu.se/xxxx.png
```

---

## 📖 使用方法

### 生成图片

```bash
# 文生图
python scripts/generate_image.py "月球上的橘猫，星空背景，写实风格"

# 指定尺寸 / 数量 / 下载到目录
python scripts/generate_image.py "星空下的未来城市" --size 1792x1024 --n 2 --output ./output

# 指定具体文件名（推荐，避免覆盖）
python scripts/generate_image.py "海边日落" --output ./output/sunset.png

# 图生图（本地图片自动上传）
python scripts/generate_image.py "改成赛博朋克雨夜，保留构图" --image "C:/path/in.png" --output ./output/result.png
```

| 参数 | 说明 | 默认 |
|------|------|------|
| 第一个位置参数 | 提示词（必填） | — |
| `--size` | 尺寸，如 `1024x1024`、`1024x768`、`1792x1024` | `1024x1024` |
| `--n` | 单次生成数量 1-4 | `1` |
| `--image` | 参考图，公网 URL 或**本地路径**（自动上传），多个用逗号分隔 | 无 |
| `--output` | 目录或具体文件路径（如 `./output/a.png`）；不填只返回 URL | 无 |
| `--name` | 自定义文件名（不含扩展名）；不填用时间戳 | 时间戳 |

### 生成视频（异步，通常 2-4 分钟）

```bash
# 文生视频
python scripts/generate_video.py "猫咪在月球上跳舞，电影感"

# 指定分辨率 / 下载到本地
python scripts/generate_video.py "海浪拍打岩石，慢镜头" --width 1152 --height 768 --output output/video.mp4

# 图生视频（本地图片自动上传）
python scripts/generate_video.py "让画面缓缓动起来，轻微镜头推移" --image "C:/path/in.png" --output output/video.mp4
```

| 参数 | 说明 | 默认 |
|------|------|------|
| 第一个位置参数 | 提示词（必填） | — |
| `--width` / `--height` | 分辨率 | `1152` / `768` |
| `--frames` | 帧数，需满足 `8n+1` 且 ≤ 441 | 服务端默认 |
| `--image` | 参考图，公网 URL 或**本地路径**（自动上传） | 无 |
| `--output` | 下载文件路径；不填只返回 URL | 无 |

---

## 💡 使用示例

### 示例 1：连贯输出一组漫画（多张独立图片）

让 Agent 先编故事，再生成 4 张**独立**漫画。关键：每张用**不同的 `--output` 文件名**，绝不互相覆盖。

```bash
python scripts/generate_image.py "四格漫画第1格：城市垃圾堆积如山，污染环境，卡通风格，统一画风" --output ./output/panel1.png
python scripts/generate_image.py "四格漫画第2格：现代化垃圾焚烧厂建立，工程施工，卡通风格，统一画风" --output ./output/panel2.png
python scripts/generate_image.py "四格漫画第3格：焚烧发电，涡轮旋转，变废为宝，卡通风格，统一画风"   --output ./output/panel3.png
python scripts/generate_image.py "四格漫画第4格：蓝天白云，清洁能源点亮城市，卡通风格，统一画风"     --output ./output/panel4.png
```

> 小贴士：让画风统一，可在每条提示词里加入相同的风格描述（如"统一卡通画风、相同色调"）。
> 即使忘记指定文件名，脚本默认用时间戳命名并对同名自动追加 `_2`，也不会覆盖。

### 示例 2：图生图改变装颜色，再用结果生成视频

把一张本地照片里人物的衣服改成白色，然后让这张新图"动起来"生成视频。

```bash
# 第 1 步：图生图——把衣服改成白色（本地图片会自动上传）
python scripts/generate_image.py "把人物的衣服改成纯白色，保持姿势、表情、背景和其他所有细节不变" \
  --image "C:/Users/you/photo.png" \
  --output ./output/white_dress.png

# 第 2 步：图生视频——用上一步保存的图生成视频
python scripts/generate_video.py "让画面缓缓动起来，衣裙随微风轻摆，轻微镜头推移，电影质感" \
  --image "./output/white_dress.png" \
  --output ./output/white_dress.mp4
```

> 说明：第 2 步的 `--image` 直接用第 1 步本地保存的图片即可，脚本会自动再上传给 Agnes；
> 你也可以把第 1 步打印出来的结果 URL 直接传给 `--image`。

---

## 🐍 在 Python 中调用

```python
import sys
sys.path.insert(0, "scripts")
from generate_image import AgnesImageGenerator
from generate_video import AgnesVideoGenerator

img = AgnesImageGenerator()
urls = img.generate("一只可爱的猫咪坐在月球上", size="1024x1024", output="output/cat.png")
print(urls)

vid = AgnesVideoGenerator()
url = vid.generate("猫咪在月球上跳舞，电影感", output_path="output/cat.mp4")
print(url)
```

---

## 📁 文件结构

```
agnes-generator/
├── SKILL.md                       # Skill 核心文档（Agent 入口）
├── README.md                      # 本文件
├── .env / .env.sample             # API Key 配置
├── docs/
│   └── changelog.md               # 更新日志
├── scripts/
│   ├── agnes_client.py            # 共享客户端：Key 轮换 + 重试 + 下载
│   ├── uploader.py                # 本地图片自动上传临时图床
│   ├── generate_image.py          # 图片生成（文生图 / 图生图）
│   └── generate_video.py          # 视频生成（文生视频 / 图生视频）
└── references/                    # 官方 API 文档 + 实测要点
    ├── agnes-image-21-flash.md
    ├── agnes-video-v2.0.md
    └── api_reference.md
```

---

## 🔧 故障排除

| 现象 | 处理 |
|------|------|
| 下载超时 / 一直连不上 | 国内环境请开启代理（"魔法"）；结果存在 Google 云存储 |
| 本地图片上传失败 | 检查网络/代理；uguu.se 不可用时可手动用 `uploader.py` 换图床 |
| 图生图报"下载图片失败" | 参考图 URL 不可被 Agnes 抓取；用本地路径让脚本自动上传（uguu.se） |
| 未找到 API Key | 在 `.env` 配置 `AGNES_API_KEY`，参考 `.env.sample` |
| 反复 401 后成功 | 网关鉴权抖动，属正常，脚本会自动重试 |
| 持续 401/403 失败 | Key 失效或权限不足，更换 `.env` 中的 Key |
| 400 参数错误 | 检查参数；图片 `response_format` 不能放顶层（脚本已处理） |
| 视频轮询超时 | 任务仍在处理，可用脚本打印的 `task_id` 稍后重新查询 |

更多实测细节见 `references/api_reference.md`。

---

## 📌 关键实测要点

1. 图片 `response_format` 必须放在 `extra_body` 内（放顶层会 400）。
2. 视频完成后视频地址在响应的 `remixed_from_video_id` 字段（不是 `video_url`）。
3. 网关偶发返回 401（即使 Key 有效），脚本会自动轮换 Key + 重试，最终稳定成功。
4. 图生图/图生视频参考图必须是公网 URL；本地图片脚本自动上传（uguu.se 实测可被 Agnes 抓取）。

---

## 📄 许可证

MIT License。本 Skill 与 Agnes AI 官方无隶属关系，使用需遵守 [Agnes AI](https://agnes-ai.com) 的服务条款与内容政策。

---

**版本**：2.0.0 ｜ **最后更新**：2026-06-02
