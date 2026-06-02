#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agnes AI 共享客户端
- 从 skill 根目录的 .env 读取配置（无论从哪个工作目录运行都能找到）
- 统一的请求方法：自动多 key 轮换 + 指数退避重试
- 关键点：Agnes 网关会偶发返回 401（即使 key 有效），因此 401 也作为可重试错误处理，
  而不是试一次就放弃。
"""

import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


# 强制使用 UTF-8 输出，解决 Windows GBK 控制台编码问题。
# 用 reconfigure（幂等）而非重新包裹 stream，避免多模块重复包裹导致 buffer 被关闭。
def _force_utf8():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


_force_utf8()

# skill 根目录（scripts 的上一级）
SKILL_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = SKILL_ROOT / ".env"

# 加载 .env（优先用 python-dotenv，没有则手动解析）
if load_dotenv is not None:
    load_dotenv(ENV_PATH)
elif ENV_PATH.exists():
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


DEFAULT_BASE_URL = "https://apihub.agnes-ai.com"


class AgnesError(Exception):
    """Agnes 客户端统一异常"""


class AgnesClient:
    """Agnes AI 通用 HTTP 客户端，负责 key 轮换与重试"""

    # 这些状态码视为「可重试」：网关偶发鉴权抖动、限流、服务端错误
    RETRYABLE_STATUS = {401, 403, 408, 429, 500, 502, 503, 504, 524}

    def __init__(self):
        self.api_keys = self._load_api_keys()
        self.base_url = os.getenv("AGNES_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
        self.timeout = int(os.getenv("AGNES_TIMEOUT", "120"))
        self.current_key_index = 0

    @staticmethod
    def _load_api_keys() -> List[str]:
        keys_str = os.getenv("AGNES_API_KEY", "")
        return [k.strip() for k in keys_str.split(",") if k.strip()]

    def ensure_keys(self):
        """确认已配置 API key，否则抛出友好提示"""
        if not self.api_keys:
            raise AgnesError(
                "未找到 API key！\n"
                f"请在 {ENV_PATH} 中配置 AGNES_API_KEY\n"
                "格式：AGNES_API_KEY=你的key（多个用英文逗号分隔）\n"
                "获取方式：https://agnes-ai.com"
            )

    def _headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_keys[self.current_key_index]}",
        }

    def _rotate_key(self):
        """轮换到下一个 key（只有多 key 时才有意义）"""
        if len(self.api_keys) > 1:
            self.current_key_index = (self.current_key_index + 1) % len(self.api_keys)
            print(f"[key] 切换到 API key {self.current_key_index + 1}/{len(self.api_keys)}")

    def request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        timeout: Optional[int] = None,
        max_attempts: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        发送请求，自动处理 key 轮换 + 重试。

        Args:
            method: "GET" 或 "POST"
            path: 以 / 开头的路径，如 "/v1/images/generations"
            payload: POST 请求体
            timeout: 单次请求超时（秒）
            max_attempts: 最大尝试次数；默认 = max(key数量 * 3, 6)

        Returns:
            解析后的 JSON dict

        Raises:
            AgnesError: 所有尝试都失败时
        """
        self.ensure_keys()
        url = f"{self.base_url}{path}"
        timeout = timeout or self.timeout
        if max_attempts is None:
            max_attempts = max(len(self.api_keys) * 3, 6)

        last_error = ""
        for attempt in range(1, max_attempts + 1):
            try:
                if method.upper() == "POST":
                    resp = requests.post(url, headers=self._headers(), json=payload, timeout=timeout)
                else:
                    resp = requests.get(url, headers=self._headers(), timeout=timeout)

                if resp.status_code == 200:
                    return resp.json()

                last_error = f"HTTP {resp.status_code}: {resp.text[:300]}"

                if resp.status_code in self.RETRYABLE_STATUS:
                    # 429/401/403：先换 key 再退避；5xx：原 key 退避重试
                    if resp.status_code in (401, 403, 429):
                        print(f"[warn] {resp.status_code} 鉴权/限流抖动，轮换 key 后重试 ({attempt}/{max_attempts})")
                        self._rotate_key()
                    else:
                        print(f"[warn] 服务端错误 {resp.status_code}，退避后重试 ({attempt}/{max_attempts})")
                    self._backoff(attempt)
                    continue

                # 不可重试的错误（如 400 参数错误）直接抛出
                raise AgnesError(f"请求失败，状态码 {resp.status_code}：{resp.text[:500]}")

            except requests.exceptions.RequestException as e:
                last_error = str(e)
                print(f"[warn] 网络异常，退避后重试 ({attempt}/{max_attempts}): {e}")
                self._rotate_key()
                self._backoff(attempt)

        raise AgnesError(f"已尝试 {max_attempts} 次仍失败。最后错误：{last_error}")

    @staticmethod
    def _backoff(attempt: int):
        """指数退避，封顶 8 秒"""
        time.sleep(min(2 ** (attempt - 1), 8))


def unique_path(path: Path) -> Path:
    """若目标文件已存在，自动追加序号（_2、_3...）避免覆盖。"""
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    i = 2
    while True:
        candidate = path.with_name(f"{stem}_{i}{suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def download_file(url: str, dest: Path, timeout: int = 120) -> bool:
    """下载文件到本地，SSL 失败时降级重试。成功返回 True"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    for verify in (True, False):
        try:
            with requests.get(url, timeout=timeout, stream=True, verify=verify) as r:
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
            return True
        except Exception as e:
            if verify:
                print(f"[retry] 下载失败（{e}），尝试关闭 SSL 校验重试...")
            else:
                print(f"[FAIL] 下载失败：{e}")
    return False
