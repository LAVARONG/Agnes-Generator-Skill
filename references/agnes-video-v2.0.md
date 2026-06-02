# Agnes-Video-V2.0 - API Reference

## Model Overview

Agnes-Video-V2.0 is a next-generation cinematic video generation model designed for high-quality **text-to-video**, **image-to-video**, **multi-image video generation**, and **keyframe animation** workflows.

It generates high-fidelity videos with strong motion consistency, scene coherence, and visual realism, enabling users to create production-ready video content from text prompts, reference images, or multiple keyframes.

Agnes-Video-V2.0 is suitable for storytelling, marketing videos, product demos, social media content, immersive visual production, and AI-powered creative workflows.

## Key Capabilities

| Capability | Description |
|-----------|-------------|
| Text-to-Video | Generate videos directly from text prompts |
| Image-to-Video | Animate a static image into a dynamic video |
| Multi-Image Video | Use multiple reference images to guide video generation |
| Keyframe Animation | Generate smooth transitions between multiple keyframes |
| Scene Motion Control | Control subject movement, camera motion, and scene dynamics through prompts |
| Visual Consistency | Maintain strong subject, style, and scene coherence across frames |
| Cinematic Output | Create visually polished videos for creative and commercial use |
| Asynchronous API | Submit a task first, then retrieve the result by task ID |

## Applicable Scenarios

| Scenario | Example Use Cases |
|----------|-----------------|
| Storytelling | Short films, narrative clips, character scenes |
| Marketing Video | Product ads, campaign videos, promotional content |
| Social Media Content | Reels, Shorts, TikTok-style videos, creative posts |
| Image Animation | Animate portraits, products, characters, or scenes |
| Product Demo | Generate product showcase videos from text or images |
| Keyframe Transition | Smoothly transition between different visual states |
| Game / App Assets | Generate dynamic visual materials for digital products |
| Immersive Content | AI-generated cinematic scenes and atmospheric videos |

## API Information

| Item | Description |
|------|-------------|
| API Endpoint - Create Task | `https://apihub.agnes-ai.com/v1/videos` |
| API Endpoint - Retrieve Result | `https://apihub.agnes-ai.com/v1/videos/{task_id}` |
| Request Method - Create Task | POST |
| Request Method - Retrieve Result | GET |
| Content-Type | `application/json` |
| Authentication Method | Bearer Token |
| Authentication Header | `Authorization: Bearer YOUR_API_KEY` |
| Task Type | Asynchronous video generation task |

## Workflow

Agnes-Video-V2.0 uses an **asynchronous task-based workflow**.

### Step 1: Create a Video Task

Send a POST request to:
```
https://apihub.agnes-ai.com/v1/videos
```
The API will return a **task ID**.

### Step 2: Retrieve the Video Result

Use the task ID to send a GET request to:
```
https://apihub.agnes-ai.com/v1/videos/{task_id}
```
The result will include task status, progress, and the final video URL when generation is completed.

## Request Parameters (Create Video Task)

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `model` | string | Yes | Fixed as `agnes-video-v2.0` |
| `prompt` | string | Yes | Text description of the video |
| `image` | string / array | No | Input image URL or image URL array |
| `mode` | string | No | Generation mode, such as `ti2vid` or `keyframes` |
| `height` | integer | No | Video height. Default: `768` |
| `width` | integer | No | Video width. Default: `1152` |
| `num_frames` | integer | No | Frame count. Must be `≤ 441` and satisfy `8n + 1` |
| `num_inference_steps` | integer | No | Number of inference steps |
| `seed` | integer | No | Random seed for reproducible results |
| `frame_rate` | number | No | Video FPS. Supported range: `...` |

## Response Format (Create Task)

```json
{
  "task_id": "task_xxx",
  "status": "processing"
}
```

## Response Format (Retrieve Result)

```json
{
  "task_id": "task_xxx",
  "status": "completed",
  "video_url": "https://..."
}
```

**Status values:**
- `processing` - Task is running
- `completed` - Video generation finished successfully
- `failed` - Task failed (check `error` field)

## Call Examples

### 1. Text-to-Video Request

```bash
curl -X POST "https://apihub.agnes-ai.com/v1/videos" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "agnes-video-v2.0",
    "prompt": "A luminous floating city above a misty canyon at sunrise, cinematic realism",
    "width": 1152,
    "height": 768
  }'
```

### 2. Image-to-Video Request

```bash
curl -X POST "https://apihub.agnes-ai.com/v1/videos" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "agnes-video-v2.0",
    "prompt": "Animate this scene with gentle camera movement and flowing fabric",
    "image": "https://example.com/input-image.png"
  }'
```

### 3. Retrieve Video Result

```bash
curl -X GET "https://apihub.agnes-ai.com/v1/videos/{task_id}" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## Recommended Prompt Structure

For better video generation results, use a clear prompt structure:

```
[Subject] + [Action / Motion] + [Scene / Environment] + [Style] + [Camera / Motion Control] + [Quality Requirements]
```

**Example:**
```
A mysterious woman walking through a rain-soaked cyberpunk street at night,
neon reflections on wet ground, cinematic realism, slow camera pan,
high visual fidelity, consistent lighting
```

## Best Practices

### For Text-to-Video
Use detailed prompts when generating complex videos. Include subject, action, environment, style, camera movement, and desired level of detail.

**Good example:**
```
A futuristic city marketplace filled with flying vehicles, holographic signs,
dense crowds, neon lighting, cinematic realism, high-fidelity motion
```

### For Image-to-Video
When animating an existing image, clearly specify the desired motion, camera movement, and what should remain unchanged.

**Good example:**
```
Gently animate the scene with flowing hair and fabric,
add subtle camera drift, preserve the original composition and lighting
```

### For Multi-Image / Keyframe Workflows
When using multiple images or keyframes, ensure clear semantic connection between frames and specify the transition style.

## Pricing

| Type | Price |
|------|-------|
| Generated Videos | Check official pricing |

## Notes

- Use `agnes-video-v2.0` as the model name.
- For text-to-video generation, `model` and `prompt` are required.
- For image-to-video generation, provide the input image URL via the `image` parameter.
- The video generation task is **asynchronous**: first POST to create a task (get `task_id`), then GET to retrieve the result.
- Poll the retrieve endpoint with the `task_id` until `status` becomes `completed`.
- Recommended polling interval: every 5-10 seconds.
- Do not expose temporary API keys in public documentation. Use `YOUR_API_KEY` in all public examples.
