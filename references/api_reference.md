# Agnes AI API 实测要点汇总

> 本文档为**实测验证**后的关键事实速查。完整官方文档见同目录：
> `agnes-image-21-flash.md`、`agnes-video-v2.0.md`。

## 基础信息

| 项 | 值 |
|----|----|
| 基础 URL | `https://apihub.agnes-ai.com` |
| 认证 | `Authorization: Bearer <API_KEY>` |
| Content-Type | `application/json` |

## 图片生成（同步）

- 端点：`POST /v1/images/generations`
- 模型：`agnes-image-2.1-flash`
- 必填：`model`、`prompt`
- 可选：`size`（如 `1024x1024`/`1024x768`/`1792x1024`）、`n`（1-4）
- **`response_format` 必须放在 `extra_body` 内**，放顶层会返回 400。
- 图生图：参考图 URL 放在 `extra_body.image`（数组）。

请求示例（文生图）：
```json
{
  "model": "agnes-image-2.1-flash",
  "prompt": "A serene mountain lake at sunrise, cinematic",
  "size": "1024x1024",
  "n": 1,
  "extra_body": { "response_format": "url" }
}
```

响应（节选）：
```json
{ "created": 1700000000, "data": [ { "url": "https://.../xxx.png" } ] }
```

## 视频生成（异步）

- 创建：`POST /v1/videos` → 返回 `task_id`（同时也有 `id`）
- 查询：`GET /v1/videos/{task_id}` → 轮询 `status`
- 模型：`agnes-video-v2.0`
- 必填：`model`、`prompt`
- 可选：`width`/`height`（默认 1152×768）、`num_frames`（`8n+1` 且 ≤441）、`image`、`mode`
- 图生视频：参考图 URL 放在**顶层** `image`，并设 `mode: "ti2vid"`。

创建响应（节选）：
```json
{ "task_id": "task_xxx", "id": "task_xxx", "status": "queued", "progress": 0 }
```

`status` 取值：`queued` → `in_progress` → `completed` / `failed`。

完成响应（节选，**注意视频地址字段**）：
```json
{
  "id": "task_xxx",
  "status": "completed",
  "progress": 100,
  "remixed_from_video_id": "https://.../video_xxx.mp4"
}
```

> ⚠️ 关键：视频完成后视频 URL 位于 **`remixed_from_video_id`** 字段，
> 并非 `video_url`。脚本已对多个可能字段做兜底提取。

## 错误码与重试策略

| 状态码 | 含义 | 脚本处理 |
|--------|------|----------|
| 200 | 成功 | 返回结果 |
| 400 | 参数错误 | 直接报错（不可重试） |
| 401 / 403 | 鉴权失败 / 抖动 | **轮换 key + 退避重试**（网关偶发 401，重试后通常成功） |
| 429 | 限流 | 轮换 key + 退避重试 |
| 5xx / 524 / 超时 | 服务端错误 | 退避重试 |

> 实测发现：即使 key 有效，网关也会**偶发返回 401**。因此脚本把 401 视为可重试错误，
> 默认最多尝试 `max(key数×3, 6)` 次，指数退避（封顶 8 秒）。

## 更新记录

| 日期 | 版本 | 说明 |
|------|------|------|
| 2026-06-02 | 2.0 | 实测验证全流程，修正 response_format/视频URL字段/重试策略 |
| 2026-06-01 | 1.0 | 初始版本（基于有限信息，含较多假设） |
