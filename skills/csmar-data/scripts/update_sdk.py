#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
更新 CSMAR SDK（dsh-csmar 技能）。

设计原则：**不判断"有没有新版"**。
厂商的包放在一个固定地址上，地址不变、内容随时可能换，靠版本号或哈希去猜
"是不是新版"并不可靠。唯一可信的信号是"取数开始失败"——那时候更新一次。

所以这个脚本只做一件事：把官方地址上的包下载下来，覆盖安装到 ~/.csmar/sdk，
并打印更新前后的版本。判断"该不该更新"是人的事。

用法：
    python update_sdk.py
    python update_sdk.py --url https://.../csmarapi.rar
    python update_sdk.py --dest D:\\csmar\\sdk
"""

import argparse
import json
import os
import ssl
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN_ROOT = HERE.parents[2]
SOURCE_FILE = PLUGIN_ROOT / "vendor" / "SOURCE.json"
HOME = Path(os.environ.get("CSMAR_HOME") or (Path.home() / ".csmar")).expanduser()


def load_source():
    if not SOURCE_FILE.exists():
        return {}
    try:
        return json.loads(SOURCE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def read_version(csmarapi_dir):
    cfg = Path(csmarapi_dir) / "config.ini"
    if not cfg.exists():
        return None
    for raw in cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
        if raw.strip().startswith("conf.version"):
            return raw.split("=", 1)[1].strip()
    return None


def download(url, dest):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # 厂商站点证书链不完整，只能跳过校验
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0",
    })
    with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
        data = resp.read()
    Path(dest).write_bytes(data)
    return data


def main():
    ap = argparse.ArgumentParser(description="下载并安装当前官方版的 CSMAR SDK")
    ap.add_argument("--url", default="", help="覆盖 SOURCE.json 里的下载地址")
    ap.add_argument("--dest", default=str(HOME / "sdk"), help="安装目录")
    args = ap.parse_args()

    source = load_source()
    url = args.url or source.get("url")
    if not url:
        sys.exit("没有可用下载地址：vendor/SOURCE.json 缺失且未给 --url")

    installed_dir = Path(args.dest) / "csmarapi"
    before = read_version(installed_dir) if installed_dir.exists() else None
    print(f"当前版本：{before or '未安装'}")
    print(f"下载地址：{url}")

    tmp = Path(tempfile.mkdtemp(prefix="csmar_upd_"))
    rar = tmp / Path(url).name
    try:
        data = download(url, rar)
    except Exception as exc:
        sys.exit(
            f"下载失败：{type(exc).__name__}: {exc}\n"
            "  先确认能打开 https://data.csmar.com/ ，公司网络/代理常会拦这类静态文件。"
        )
    print(f"下载完成：{len(data):,} 字节，开始安装……")

    installer = HERE / "install_sdk.py"
    result = subprocess.run(
        [sys.executable, str(installer), str(rar), "--dest", args.dest, "--force"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    print(result.stdout.strip() or result.stderr.strip())
    if result.returncode != 0:
        sys.exit(result.returncode)

    after = read_version(installed_dir)
    print(f"\n完成：{before or '无'} → {after or '未知'}")
    if before == after:
        print("版本号没变。若取数仍在报错，先跑 doctor.py --deep 看是登录还是权限问题。")


if __name__ == "__main__":
    main()
