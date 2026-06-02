#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地图片临时上传工具。

Agnes 的图生图 / 图生视频只接受**公网可访问的 URL**，无法读取本地文件或 file:// 路径。
本模块把本地图片上传到临时图床并返回直链 URL，供 --image 使用。

图床（按顺序尝试，自动容错）：
  1. uguu.se      —— 免登录，文件约保留 48 小时，返回 CDN 直链。
                     【实测 Agnes 服务端能成功抓取，作为首选】
  2. tmpfiles.org —— 免登录，约保留 1 小时。注意：实测 Agnes 服务端抓取该域名常失败
                     （"下载图片失败"），仅作为兜底，可能不可用于图生图/图生视频。

也可作为命令行单独使用（上传本地图片，打印公网 URL）：
  python scripts/uploader.py "C:/path/to/image.png"
"""

import os
import sys
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse, unquote

import requests

# 用 reconfigure（幂等）确保 UTF-8 输出，避免与其他模块重复包裹 stream
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AgnesGenerator/2.0"}


class UploadError(Exception):
    """上传失败异常"""


def _file_uri_to_path(value: str) -> Optional[str]:
    """把 file:///C:/... 形式转换为本地路径；非 file:// 返回 None"""
    if not value.lower().startswith("file:"):
        return None
    parsed = urlparse(value)
    path = unquote(parsed.path)
    # Windows: /C:/Users/... -> C:/Users/...
    if os.name == "nt" and path.startswith("/") and len(path) > 2 and path[2] == ":":
        path = path[1:]
    return path


def is_remote_url(value: str) -> bool:
    """是否已是公网 http(s) URL"""
    return value.lower().startswith(("http://", "https://"))


def _upload_tmpfiles(data: bytes, filename: str, timeout: int) -> str:
    r = requests.post(
        "https://tmpfiles.org/api/v1/upload",
        files={"file": (filename, data, "application/octet-stream")},
        headers=_UA,
        timeout=timeout,
    )
    r.raise_for_status()
    viewer = r.json()["data"]["url"]
    # 转直链：tmpfiles.org/xxx -> tmpfiles.org/dl/xxx
    return viewer.replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)


def _upload_uguu(data: bytes, filename: str, timeout: int) -> str:
    r = requests.post(
        "https://uguu.se/upload",
        files={"files[]": (filename, data, "application/octet-stream")},
        headers=_UA,
        timeout=timeout,
    )
    r.raise_for_status()
    return r.json()["files"][0]["url"]


# 上传器列表，按顺序尝试（uguu 优先，Agnes 服务端能可靠抓取）
_UPLOADERS = [("uguu.se", _upload_uguu), ("tmpfiles.org", _upload_tmpfiles)]


def upload_local_image(path: str, timeout: int = 60) -> str:
    """
    上传本地图片，返回公网直链 URL。

    Args:
        path: 本地文件路径
        timeout: 单次上传超时（秒）

    Returns:
        公网可访问的图片 URL

    Raises:
        UploadError: 文件不存在或所有图床都失败
    """
    p = Path(path)
    if not p.exists() or not p.is_file():
        raise UploadError(f"本地图片不存在: {path}")

    data = p.read_bytes()
    filename = p.name
    errors = []
    for host, fn in _UPLOADERS:
        try:
            print(f"[upload] 正在上传到 {host} ...")
            url = fn(data, filename, timeout)
            print(f"[OK] 上传成功: {url}")
            return url
        except Exception as e:
            errors.append(f"{host}: {e}")
            print(f"[warn] {host} 上传失败，尝试下一个图床...")

    raise UploadError("所有图床上传失败：\n  " + "\n  ".join(errors))


def resolve_image_input(value: str, timeout: int = 60) -> str:
    """
    把 --image 的取值统一解析为公网 URL：
    - 已是 http(s) URL：原样返回
    - file:// URL：转本地路径后上传
    - 本地路径：直接上传
    """
    if is_remote_url(value):
        return value
    local = _file_uri_to_path(value) or value
    return upload_local_image(local, timeout=timeout)


def resolve_image_inputs(values: List[str], timeout: int = 60) -> List[str]:
    """批量解析多个图片输入为公网 URL 列表"""
    return [resolve_image_input(v, timeout=timeout) for v in values]


def main():
    if len(sys.argv) < 2:
        print('用法: python uploader.py "本地图片路径" [更多路径...]')
        print('示例: python uploader.py "C:/Users/me/pic.png"')
        sys.exit(1)
    try:
        for arg in sys.argv[1:]:
            url = resolve_image_input(arg)
            print(url)
    except UploadError as e:
        print(f"[FAIL] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
