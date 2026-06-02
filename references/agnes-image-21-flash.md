# Agnes Image 2.1 Flash - API Reference

## Model Overview

Agnes Image 2.1 Flash is an upgraded image generation model by Sapiens AI, supporting both **text-to-image** and **image-to-image** workflows.

Compared with previous versions, Agnes Image 2.1 Flash provides improved performance for **high-information-density images**, making it more suitable for scenarios that require complex visual details, richer composition, and clearer semantic alignment.

## Key Capabilities

| Capability | Description |
|-----------|-------------|
| Text-to-Image | Generate high-quality images from natural language prompts |
| Image-to-Image | Transform or refine existing images based on prompt instructions |
| High-Information-Density Image Optimization | Improved handling of images with rich details, complex layouts, and dense visual elements |
| Composition Preservation | Preserve the original composition when editing or transforming input images |
| Flexible Size Control | Supports custom output sizes such as `1024x768` |
| URL Response | Return generated image results as accessible URLs |

## Applicable Scenarios

| Scenario | Example Use Cases |
|----------|-----------------|
| Creative Design | Concept art, visual exploration, poster drafts |
| Marketing Content | Campaign images, product visuals, social media creatives |
| High-Density Visual Generation | Detailed scenes, rich compositions, complex environments |
| Image Transformation | Style transfer, scene re-lighting, background transformation |
| Content Production | App assets, thumbnails, banners, storytelling visuals |

## API Information

| Item | Description |
|------|-------------|
| API Endpoint | `https://apihub.agnes-ai.com/v1/images/generations` |
| Request Method | POST |
| Content-Type | `application/json` |
| Authentication | Bearer Token |

**Authentication Header:**
```
Authorization: Bearer YOUR_API_KEY
```

## Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `model` | string | Yes | Fixed as `agnes-image-2.1-flash` |
| `prompt` | string | Yes | Text instruction for image generation or image editing |
| `size` | string | No | Output image size, such as `1024x768` |
| `extra_body` | object | No | Additional parameters for advanced workflows |
| `extra_body.image` | array | No | Input image URLs for image-to-image generation |
| `extra_body.response_format` | string | No | Response format, such as `url` |

## Call Examples

### 1. Text-to-Image Request

```bash
curl -X POST "https://apihub.agnes-ai.com/v1/images/generations" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "agnes-image-2.1-flash",
    "prompt": "A luminous floating city above a misty canyon at sunrise, cinematic realism",
    "size": "1024x768"
  }'
```

### 2. Image-to-Image Request

```bash
curl -X POST "https://apihub.agnes-ai.com/v1/images/generations" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "agnes-image-2.1-flash",
    "prompt": "Transform the scene into a rainy cyberpunk night with neon reflections while preserving the composition",
    "size": "1024x768",
    "extra_body": {
      "image": [
        "https://example.com/input-image.png"
      ],
      "response_format": "url"
    }
  }'
```

## Recommended Prompt Structure

For better image generation results, use a clear prompt structure:

```
[Subject] + [Scene / Environment] + [Style] + [Lighting] + [Composition] + [Quality Requirements]
```

**Example:**
```
A luminous floating city above a misty canyon at sunrise, cinematic realism, wide-angle composition, rich architectural details, soft golden light, high visual density
```

For image-to-image tasks, clearly describe what should change and what should remain unchanged.

## Best Practices

### For Text-to-Image
Use detailed prompts when generating complex images. Include subject, environment, style, lighting, camera angle, and desired level of detail.

**Good example:**
```
A futuristic city marketplace filled with flying vehicles, holographic signs, dense crowds, neon lighting, cinematic realism, ultra-detailed, high-information-density composition
```

### For Image-to-Image
When editing an existing image, clearly specify both the transformation and the preservation requirements.

**Good example:**
```
Convert the image into a fantasy winter landscape, add snow, warm window lights, and a magical atmosphere, while preserving the original building structure and camera angle.
```

### For High-Information-Density Images
Agnes Image 2.1 Flash is optimized for complex and detail-rich visuals. For best results, describe the visual hierarchy clearly.

**Recommended elements:**
- Main subject
- Background environment
- Important secondary details
- Style and lighting
- Composition constraints
- What should remain unchanged (if using image-to-image)

## Pricing

| Type | Price |
|------|-------|
| Generated Images | $0.003 / image |

## Notes

- Use `agnes-image-2.1-flash` as the model name.
- For text-to-image generation, `model` and `prompt` are required.
- For image-to-image generation, provide the input image URL under `extra_body.image`.
- Use `response_format: "url"` when you want the generated result returned as an image URL.
- Do not expose temporary API keys in public documentation. Use `YOUR_API_KEY` in all public examples.
- The `response_format` parameter is passed inside `extra_body`, not at the top level.
- Top-level `response_format` parameter is **NOT** supported and will cause a 400 error.
