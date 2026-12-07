#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
CSMAR 环境体检（dsh-csmar 技能）。

检查：Python 版本 / 系统 / SDK 位置 / 依赖 / 账号环境变量 / token 残留；
加 --deep 会真的登录一次并列举数据库，确认权限确实开通。
"""

import argparse
import importlib
import os
import platform
import sys
from pathlib import Path

HOME = Path(os.environ.get("CSMAR_HOME") or (Path.home() / ".csmar")).expanduser()
TOKEN_FILE = HOME / "token.txt"


def line(ok, title, detail=""):
    mark = {True: "[ ok ]", False: "[FAIL]", None: "[ -- ]"}[ok]
    print(f"{mark} {title}" + (f"    {detail}" if detail else ""))


def check_python():
    v = sys.version_info
    ok = (v.major, v.minor) >= (3, 6)
    line(ok, f"Python {platform.python_version()}", "" if ok else "需要 3.6+")
    if platform.system() != "Windows":
        line(False, "操作系统", f"{platform.system()}：官方 SDK 仅支持 Windows")
    else:
        line(True, "操作系统 Windows")


def check_sdk():
    candidates = [os.environ.get("CSMAR_SDK_PATH"), str(HOME / "sdk")]
    try:
        import site

        candidates.extend(site.getsitepackages())
        candidates.append(site.getusersitepackages())
    except Exception:
        pass

    for raw in candidates:
        if not raw:
            continue
        path = Path(raw)
        svc = path / "csmarapi" / "CsmarService.py"
        if svc.exists():
            if str(path) not in sys.path:
                sys.path.insert(0, str(path))
            line(True, "SDK 位置", f"{path}  (version: {read_version(path)})")
            return True
    line(False, "SDK 位置", "未找到 csmarapi/CsmarService.py")
    print("      → python install_sdk.py \"<SDK 压缩包或目录>\"")
    return False


def read_version(sdk_path):
    cfg = sdk_path / "csmarapi" / "config.ini"
    if not cfg.exists():
        return "?"
    for raw in cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
        if raw.strip().startswith("conf.version"):
            return raw.split("=", 1)[1].strip()
    return "?"


def check_deps():
    for mod, pip_name in [("pandas", "pandas"), ("urllib3", "urllib3"),
                          ("websocket", "websocket-client"), ("prettytable", "prettytable")]:
        try:
            m = importlib.import_module(mod)
            line(True, f"依赖 {mod}", getattr(m, "__version__", ""))
        except ImportError:
            line(False, f"依赖 {mod}", f"pip install {pip_name}")


def check_env():
    user = os.environ.get("CSMAR_USER", "")
    pwd = os.environ.get("CSMAR_PWD", "")
    line(bool(user and pwd), "账号环境变量", "已配置" if user and pwd else
         "未配置（有有效 token 时可跳过）")


def check_token():
    if not TOKEN_FILE.exists():
        line(None, "登录态", f"{TOKEN_FILE} 不存在（首次登录后生成）")
        return
    lines = TOKEN_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()
    token = lines[0].strip() if lines else ""
    if token:
        line(True, "登录态", f"token 长度 {len(token)}，位置 {TOKEN_FILE}")
    else:
        line(False, "登录态", "token.txt 首行为空（上次登录失败的残留），删除后重登")


def check_deep():
    try:
        from csmarapi.CsmarService import CsmarService
    except ImportError:
        line(False, "实调登录", "SDK 未就绪")
        return

    HOME.mkdir(parents=True, exist_ok=True)
    os.chdir(HOME)
    try:
        svc = CsmarService()
        user, pwd = os.environ.get("CSMAR_USER"), os.environ.get("CSMAR_PWD")
        if user and pwd:
            svc.login(user, pwd, os.environ.get("CSMAR_LANG", "0"))
        dbs = svc.getListDbs()
        items = list(dbs) if dbs else []
        line(bool(items), "实调 getListDbs()", f"{len(items)} 个库")
        if items:
            names = [(d.get("databaseName") if isinstance(d, dict) else str(d)) for d in items[:5]]
            print("      前 5 个：", "、".join(names))
        else:
            hint_update()
    except Exception as exc:
        line(False, "实调登录/取库", f"{type(exc).__name__}: {exc}")
        hint_update()


def hint_update():
    print("      若之前能正常取数，现在突然失败，很可能是 SDK 落后于服务端：")
    print(f'        python "{Path(__file__).with_name("update_sdk.py")}"')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deep", action="store_true", help="真的登录并列举数据库")
    args = ap.parse_args()

    print("=" * 62)
    print("CSMAR 环境体检")
    print("=" * 62)
    check_python()
    has_sdk = check_sdk()
    check_deps()
    check_env()
    check_token()
    if args.deep and has_sdk:
        print("-" * 62)
        check_deep()
    print("=" * 62)
    print(f"状态目录：{HOME}")


if __name__ == "__main__":
    main()
