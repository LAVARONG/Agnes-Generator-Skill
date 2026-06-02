#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agnes AI 图片生成脚本（agnes-image-2.1-flash）

支持：
- 文生图（text-to-image）
- 图生图（image-to-image，通过 --image 传入参考图 URL）
- 多 API key 自动轮换 + 健壮重试

用法：
  python generate_image.py "提示词"
  python generate_image.py "提示词" --size 1024x768 --output ./output
  python generate_image.py "把场景改成赛博朋克雨夜" --image https://xxx/in.png --output ./output

注意（来自官方文档）：
- response_format 必须放在 extra_body 内，放顶层会导致 400 错误。
- 图生图时参考图 URL 放在 extra_body.image（数组）。
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import List, Optional

# 确保能 import 同目录下的模块（无论从哪个 cwd 运行）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agnes_client import AgnesClient, AgnesError, download_file, unique_path  # noqa: E402
from uploader import resolve_image_inputs  # noqa: E402

# 支持的图片扩展名（用于判断 --output 是文件还是目录）
_IMG_EXTS = (".png", ".jpg", ".jpeg", ".webp")


class AgnesImageGenerator:
    """Agnes AI 图片生成器"""

    def __init__(self):
        self.client = AgnesClient()

    @property
    def api_keys(self) -> List[str]:
        return self.client.api_keys

    def generate(
        self,
        prompt: str,
        model: str = "agnes-image-2.1-flash",
        size: str = "1024x1024",
        n: int = 1,
        image: Optional[List[str]] = None,
        output: Optional[str] = None,
        name: Optional[str] = None,
    ) -> List[str]:
        """
        生成图片。

        Args:
            prompt: 图片描述（必填）
            model: 模型名称
            size: 图片尺寸，如 1024x1024 / 1024x768 / 1792x1024
            n: 生成数量（1-4）
            image: 参考图 URL 列表（图生图时使用）
            output: 输出位置。可为目录（自动命名），也可为具体文件路径（如 a/b/panel1.png）。
            name: 自定义文件名（不含扩展名）；不传则用时间戳，保证多次调用不互相覆盖。

        Returns:
            生成图片的 URL 列表
        """
        if not prompt:
            raise ValueError("prompt 不能为空")

        # 本地图片/ file:// 自动上传为公网 URL（Agnes 只能读取公网 URL）
        if image:
            image = resolve_image_inputs(image, timeout=self.client.timeout)

        mode = "图生图" if image else "文生图"
        print(f"[Image] 开始生成（{mode}）")
        print(f"   模型: {model}")
        print(f"   提示词: {prompt}")
        print(f"   尺寸: {size}  数量: {n}")
        if image:
            print(f"   参考图: {image}")

        payload = {
            "model": model,
            "prompt": prompt,
            "n": min(max(n, 1), 4),
            "size": size,
        }

        # 图生图：参考图与 response_format 都放进 extra_body
        extra_body = {"response_format": "url"}
        if image:
            extra_body["image"] = image
        payload["extra_body"] = extra_body

        data = self.client.request("POST", "/v1/images/generations", payload)

        if "data" not in data:
            raise AgnesError(f"API 响应格式异常：{json.dumps(data, ensure_ascii=False)[:500]}")

        urls = [item.get("url") for item in data["data"] if item.get("url")]
        if not urls:
            raise AgnesError(f"未获取到图片 URL：{json.dumps(data, ensure_ascii=False)[:500]}")

        print(f"[OK] 成功生成 {len(urls)} 张图片")

        if output:
            self._save(urls, output, name)

        return urls

    def _save(self, urls: List[str], output: str, name: Optional[str]):
        """把生成的图片下载到本地，自动避免覆盖。"""
        out = Path(output)
        # 判断 output 是文件路径还是目录
        is_file_path = out.suffix.lower() in _IMG_EXTS
        if is_file_path:
            target_dir = out.parent
            base = out.stem
            ext = out.suffix
        else:
            target_dir = out
            base = name or f"agnes_{time.strftime('%Y%m%d_%H%M%S')}"
            ext = ".png"

        for i, url in enumerate(urls, 1):
            # 单张：用 base 本身；多张：加序号
            fname = f"{base}{ext}" if len(urls) == 1 else f"{base}_{i}{ext}"
            dest = unique_path(target_dir / fname)  # 已存在则自动追加序号，绝不覆盖
            if download_file(url, dest, timeout=self.client.timeout):
                print(f"[OK] 已保存: {dest.resolve()}")


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print('  python generate_image.py "提示词" [--size 1024x1024] [--n 1] [--image URL] [--output 目录或文件] [--name 文件名]')
        print()
        print("示例:")
        print('  python generate_image.py "月球上的橘猫，星空背景，写实风格"')
        print('  python generate_image.py "星空下的城市" --size 1792x1024 --output ./output')
        print('  # 多次调用建议指定 --output 为具体文件名，或用 --name，避免互相覆盖：')
        print('  python generate_image.py "第1格：垃圾围城" --output ./output/panel1.png')
        print('  python generate_image.py "第2格：焚烧厂" --output ./output --name panel2')
        print('  python generate_image.py "改成赛博朋克雨夜" --image https://xxx/in.png --output ./output')
        sys.exit(1)

    prompt = sys.argv[1]
    model = "agnes-image-2.1-flash"
    size = "1024x1024"
    n = 1
    image: Optional[List[str]] = None
    output = None
    name = None

    i = 2
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--model" and i + 1 < len(sys.argv):
            model = sys.argv[i + 1]; i += 2
        elif arg == "--size" and i + 1 < len(sys.argv):
            size = sys.argv[i + 1]; i += 2
        elif arg == "--n" and i + 1 < len(sys.argv):
            n = int(sys.argv[i + 1]); i += 2
        elif arg == "--image" and i + 1 < len(sys.argv):
            image = [u.strip() for u in sys.argv[i + 1].split(",") if u.strip()]; i += 2
        elif arg == "--output" and i + 1 < len(sys.argv):
            output = sys.argv[i + 1]; i += 2
        elif arg == "--name" and i + 1 < len(sys.argv):
            name = sys.argv[i + 1]; i += 2
        else:
            i += 1

    try:
        generator = AgnesImageGenerator()
        generator.client.ensure_keys()

        urls = generator.generate(
            prompt=prompt, model=model, size=size, n=n, image=image, output=output, name=name
        )

        print()
        print("=" * 60)
        print("[OK] 图片生成成功！")
        print("=" * 60)
        for idx, url in enumerate(urls, 1):
            print(f"图片 {idx}: {url}")
        print("=" * 60)

    except (AgnesError, ValueError) as e:
        print()
        print("=" * 60)
        print("[FAIL] 生成失败！")
        print("=" * 60)
        print(str(e))
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
