#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agnes AI 视频生成脚本（agnes-video-v2.0）

异步任务流程：
  1. POST /v1/videos          创建任务，返回 task_id
  2. GET  /v1/videos/{task_id} 轮询状态，直到 completed 拿到 video_url

支持：
- 文生视频（text-to-video）
- 图生视频（image-to-video，通过 --image 传入参考图 URL）
- 多 API key 自动轮换 + 健壮重试

用法：
  python generate_video.py "提示词"
  python generate_video.py "提示词" --width 1152 --height 768 --frames 81 --output output/v.mp4
  python generate_video.py "让画面动起来" --image https://xxx/in.png --output output/v.mp4
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agnes_client import AgnesClient, AgnesError, download_file, unique_path  # noqa: E402
from uploader import resolve_image_input  # noqa: E402


class AgnesVideoGenerator:
    """Agnes AI 视频生成器"""

    def __init__(self):
        self.client = AgnesClient()
        # 视频任务创建可能较慢，单独给一个更长的提交超时
        self.submit_timeout = max(self.client.timeout, 180)

    @property
    def api_keys(self) -> List[str]:
        return self.client.api_keys

    @staticmethod
    def _extract_video_url(data: dict) -> Optional[str]:
        """
        从任务结果中提取视频 URL。
        注意：当前 Agnes 接口把视频地址放在 remixed_from_video_id 字段（而非 video_url），
        因此这里按多个可能字段依次查找，并做兜底扫描。
        """
        for key in ("video_url", "url", "output_url", "output", "remixed_from_video_id"):
            v = data.get(key)
            if isinstance(v, str) and v.startswith("http"):
                return v
        # 兜底：扫描任意以 http 开头且像视频文件的字符串
        for v in data.values():
            if isinstance(v, str) and v.startswith("http") and \
                    any(v.lower().endswith(ext) for ext in (".mp4", ".mov", ".webm")):
                return v
        return None

    def _poll(self, task_id: str, max_wait: int = 600, interval: int = 6) -> Optional[str]:
        """轮询任务状态直到完成，返回视频 URL"""
        print(f"[wait] 等待视频生成完成... (task_id={task_id})")
        start = time.time()
        while time.time() - start < max_wait:
            data = self.client.request("GET", f"/v1/videos/{task_id}", timeout=30)
            status = data.get("status", "unknown")

            if status == "completed":
                print("[OK] 视频生成完成！")
                url = self._extract_video_url(data)
                if not url:
                    raise AgnesError(
                        f"任务已完成但未找到视频 URL，完整响应：{json.dumps(data, ensure_ascii=False)[:500]}"
                    )
                return url
            if status == "failed":
                raise AgnesError(f"视频生成失败：{data.get('error', '未知错误')}")

            elapsed = int(time.time() - start)
            progress = data.get("progress", "")
            print(f"   状态: {status} {progress}  (已等待 {elapsed}s)")
            time.sleep(interval)

        raise AgnesError(f"轮询超时（{max_wait}s），任务可能仍在处理，稍后可用 task_id 重新查询：{task_id}")

    def generate(
        self,
        prompt: str,
        model: str = "agnes-video-v2.0",
        width: int = 1152,
        height: int = 768,
        num_frames: Optional[int] = None,
        image: Optional[str] = None,
        output_path: Optional[str] = None,
        max_wait: int = 600,
    ) -> str:
        """
        生成视频。

        Args:
            prompt: 视频描述（必填）
            model: 模型名称
            width/height: 视频分辨率（默认 1152x768）
            num_frames: 帧数，需满足 8n+1 且 <=441（可选，默认由服务端决定）
            image: 参考图 URL（图生视频时使用）
            output_path: 若提供则下载视频到该路径
            max_wait: 轮询最大等待秒数

        Returns:
            视频 URL（或本地路径，若指定 output_path 且下载成功）
        """
        if not prompt:
            raise ValueError("prompt 不能为空")

        # 本地图片/ file:// 自动上传为公网 URL（Agnes 只能读取公网 URL）
        if image:
            image = resolve_image_input(image, timeout=self.client.timeout)

        mode = "图生视频" if image else "文生视频"
        print(f"[Video] 开始生成（{mode}）")
        print(f"   模型: {model}")
        print(f"   提示词: {prompt}")
        print(f"   尺寸: {width}x{height}")
        if num_frames:
            print(f"   帧数: {num_frames}")
        if image:
            print(f"   参考图: {image}")

        payload = {"model": model, "prompt": prompt, "width": width, "height": height}
        if num_frames:
            payload["num_frames"] = num_frames
        if image:
            payload["image"] = image
            payload["mode"] = "ti2vid"

        # Step 1: 创建任务
        print("[submit] 提交生成任务...")
        data = self.client.request("POST", "/v1/videos", payload, timeout=self.submit_timeout)

        task_id = data.get("task_id") or data.get("id")
        if not task_id:
            raise AgnesError(f"未获取到 task_id：{json.dumps(data, ensure_ascii=False)[:500]}")
        print(f"[OK] 任务已创建: {task_id}")

        # Step 2: 轮询结果
        video_url = self._poll(task_id, max_wait=max_wait)
        if not video_url:
            raise AgnesError("未获取到视频 URL")
        print(f"[link] 视频 URL: {video_url}")

        # 可选下载
        if output_path:
            dest = unique_path(Path(output_path))  # 已存在则自动追加序号，绝不覆盖
            if download_file(video_url, dest, timeout=self.submit_timeout):
                print(f"[OK] 视频已保存: {dest.resolve()}")
                return str(dest.resolve())
            print(f"[warn] 下载失败，请手动访问 URL: {video_url}")

        return video_url


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print('  python generate_video.py "提示词" [--width 1152] [--height 768] [--frames 81] [--image URL] [--output 路径]')
        print()
        print("示例:")
        print('  python generate_video.py "猫咪在月球上跳舞，电影感"')
        print('  python generate_video.py "海浪拍打岩石" --output output/video.mp4')
        print('  python generate_video.py "让画面缓缓动起来" --image https://xxx/in.png --output output/video.mp4')
        sys.exit(1)

    prompt = sys.argv[1]
    model = "agnes-video-v2.0"
    width = 1152
    height = 768
    num_frames: Optional[int] = None
    image: Optional[str] = None
    output_path = None

    i = 2
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--model" and i + 1 < len(sys.argv):
            model = sys.argv[i + 1]; i += 2
        elif arg == "--width" and i + 1 < len(sys.argv):
            width = int(sys.argv[i + 1]); i += 2
        elif arg == "--height" and i + 1 < len(sys.argv):
            height = int(sys.argv[i + 1]); i += 2
        elif arg == "--frames" and i + 1 < len(sys.argv):
            num_frames = int(sys.argv[i + 1]); i += 2
        elif arg == "--image" and i + 1 < len(sys.argv):
            image = sys.argv[i + 1]; i += 2
        elif arg == "--output" and i + 1 < len(sys.argv):
            output_path = sys.argv[i + 1]; i += 2
        else:
            i += 1

    try:
        generator = AgnesVideoGenerator()
        generator.client.ensure_keys()

        result = generator.generate(
            prompt=prompt, model=model, width=width, height=height,
            num_frames=num_frames, image=image, output_path=output_path,
        )

        print()
        print("=" * 60)
        print("[OK] 视频生成成功！")
        print("=" * 60)
        print(f"结果: {result}")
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
