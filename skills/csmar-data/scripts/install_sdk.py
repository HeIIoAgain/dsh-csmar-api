#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
安装 CSMAR-PYTHON SDK（dsh-csmar 技能）。

厂商给的是 zip 或 rar，解压后必须得到 `csmarapi/CsmarService.py` 这一层。
压缩包经常多套一层目录（CSMAR-PYTHON/csmarapi/...），手工解压十次错八次，
本脚本会自己找到真正的包并放到位。

默认装到 ~/.csmar/sdk（CSMAR_HOME 可覆盖），不污染 Python 环境；
query.py / doctor.py 会自动认这个位置。

用法：
    python install_sdk.py "D:\\下载\\csmarapi.rar"
    python install_sdk.py CSMAR-PYTHON.zip --force
    python install_sdk.py "D:\\解压后的目录"
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HOME = Path(os.environ.get("CSMAR_HOME") or (Path.home() / ".csmar")).expanduser()
# scripts -> csmar-data -> skills -> 插件根目录
PLUGIN_ROOT = Path(__file__).resolve().parents[3]
VENDOR_SDK = PLUGIN_ROOT / "vendor" / "csmarapi"


def find_csmarapi(root):
    for dirpath, _dirs, files in os.walk(root):
        if os.path.basename(dirpath).lower() == "csmarapi" and "CsmarService.py" in files:
            return Path(dirpath)
    return None


def main():
    ap = argparse.ArgumentParser(description="安装 CSMAR-PYTHON SDK")
    ap.add_argument("path", nargs="?", help="SDK 压缩包（zip/rar）或已解压目录；省略则用插件内置的 vendor/csmarapi")
    ap.add_argument("--dest", default=str(HOME / "sdk"), help="安装目标目录")
    ap.add_argument("--force", action="store_true", help="覆盖已存在的 csmarapi")
    args = ap.parse_args()

    if args.path:
        src = Path(args.path).expanduser()
        if not src.exists():
            sys.exit(f"路径不存在：{src}")
    else:
        src = VENDOR_SDK
        if not (src / "CsmarService.py").exists():
            sys.exit(
                "插件里没有内置 SDK，也没给路径。\n"
                "  用法：python install_sdk.py \"D:\\下载\\csmarapi.rar\""
            )
        print("使用插件内置的 SDK（vendor/csmarapi）")

    dest = Path(args.dest).expanduser()
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / "csmarapi"

    if target.exists() and not args.force:
        sys.exit(f"{target} 已存在；确认覆盖加 --force")

    work = Path(tempfile.mkdtemp(prefix="csmar_sdk_"))
    try:
        if src.is_dir():
            scan_root = src
        elif zipfile.is_zipfile(src):
            with zipfile.ZipFile(src) as zf:
                names = zf.namelist()
                bad = [n for n in names if n.startswith(("/", "\\")) or ".." in n]
                if bad:
                    sys.exit(f"压缩包含可疑路径，已中止：{bad[:3]}")
                zf.extractall(work)
            print(f"已解压 {len(names)} 个条目")
            scan_root = work
        else:
            tar = shutil.which("tar")
            if not tar:
                sys.exit("既不是 zip 也找不到 tar；请手动解压后把目录传进来")
            r = subprocess.run([tar, "-xf", str(src), "-C", str(work)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                sys.exit(f"解压失败（rar 可能需要先装 WinRAR/7-Zip）：{r.stderr[:200]}")
            print("已用 bsdtar 解压 rar")
            scan_root = work

        found = find_csmarapi(scan_root)
        if found is None:
            print("没找到 csmarapi/CsmarService.py，压缩包顶层是：")
            for name in sorted(os.listdir(scan_root))[:10]:
                print("   ", name)
            sys.exit("确认拿到的是 CSMAR-PYTHON 包，而不是接口文档或别的工具")

        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(found, target)

        files = sorted(p.name for p in target.iterdir())
        print(f"[ok] 已安装到：{target}")
        print(f"     关键文件 CsmarService.py {'存在' if 'CsmarService.py' in files else '缺失！'}")
        print("\n下一步：")
        print('  $env:CSMAR_USER = "账号"')
        print('  $env:CSMAR_PWD  = "密码"')
        print("  python doctor.py --deep")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
