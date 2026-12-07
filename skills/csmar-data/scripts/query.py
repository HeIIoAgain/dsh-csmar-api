#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
CSMAR 取数 CLI（dsh-csmar 技能）。

子命令：
    dbs                         列出账号可见的数据库
    tables <库名>               列出库下的表（含英文表名与时间跨度）
    fields <表名>               列出字段（英文代码 + 中文名）
    preview <表名>              预览若干行
    count --table ...           只查条数
    pull  --table ...           取数，超 20 万条自动分页，带 30 分钟缓存

状态目录：~/.csmar/（CSMAR_HOME 可覆盖），内含 sdk/、token.txt、cache/。
账号：环境变量 CSMAR_USER / CSMAR_PWD；token 未过期时可不设。
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get("CSMAR_HOME") or (Path.home() / ".csmar")).expanduser()
SDK_DIR = HOME / "sdk"
CACHE_DIR = HOME / "cache"
TOKEN_FILE = HOME / "token.txt"
CACHE_TTL = 30 * 60  # 与服务端"同条件 30 分钟只准执行一次"对齐


def find_sdk():
    candidates = [
        os.environ.get("CSMAR_SDK_PATH"),
        str(SDK_DIR),
    ]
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
        if (path / "csmarapi" / "CsmarService.py").exists():
            return path
    return None


def ensure_sdk():
    found = find_sdk()
    if found is None:
        sys.exit(
            "没找到 CSMAR SDK。先装：\n"
            "  python install_sdk.py \"<SDK 压缩包或目录>\"\n"
            "或把 CSMAR_SDK_PATH 指到含 csmarapi 的目录。"
        )
    if str(found) not in sys.path:
        sys.path.insert(0, str(found))
    return found


def token_ok():
    if not TOKEN_FILE.exists():
        return False
    try:
        first = TOKEN_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return False
    return bool(first and first[0].strip())


def connect(relogin=False):
    HOME.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(HOME)  # SDK 把 token.txt 写在当前目录，固定住它

    from csmarapi.CsmarService import CsmarService

    svc = CsmarService()
    if relogin or not token_ok():
        user = os.environ.get("CSMAR_USER", "")
        pwd = os.environ.get("CSMAR_PWD", "")
        if not (user and pwd):
            sys.exit(
                "没有可用登录态，且未设置账号。先设置：\n"
                '  $env:CSMAR_USER = "账号"\n'
                '  $env:CSMAR_PWD  = "密码"\n'
                "或在校内 IP 下直接查询（仅限单表）。"
            )
        svc.login(user, pwd, os.environ.get("CSMAR_LANG", "0"))
        if not token_ok():
            sys.exit("登录失败：账号或密码不对，或该账号没有接口权限。")
    return svc


def name_of(item, *keys):
    if isinstance(item, dict):
        for key in keys:
            if item.get(key):
                return str(item[key])
        return json.dumps(item, ensure_ascii=False)
    return str(item)


def cache_key(args, page_size):
    raw = "|".join([
        args.table or "",
        ",".join(sorted(c.strip() for c in (args.cols or "").split(",") if c.strip())),
        args.cond or "",
        args.start or "",
        args.end or "",
        str(page_size),
    ])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def read_cache(key):
    meta = CACHE_DIR / f"{key}.json"
    data = CACHE_DIR / f"{key}.csv"
    if not (meta.exists() and data.exists()):
        return None
    try:
        info = json.loads(meta.read_text(encoding="utf-8"))
    except Exception:
        return None
    if time.time() - info.get("ts", 0) > CACHE_TTL:
        return None
    import pandas as pd

    return pd.read_csv(data, dtype=str)


def write_cache(key, df, args):
    import pandas as pd

    data = CACHE_DIR / f"{key}.csv"
    df.to_csv(data, index=False, encoding="utf-8-sig")
    (CACHE_DIR / f"{key}.json").write_text(
        json.dumps({"ts": time.time(), "table": args.table, "cond": args.cond}, ensure_ascii=False),
        encoding="utf-8",
    )


def parse_cols(raw):
    cols = [c.strip() for c in (raw or "").split(",") if c.strip()]
    if not cols:
        sys.exit("--cols 必填；先跑 `fields <表名>` 看字段代码。")
    return cols


def cmd_dbs(svc, args):
    dbs = svc.getListDbs() or []
    for i, db in enumerate(dbs, 1):
        print(f"{i:>3}. {name_of(db, 'databaseName', 'name')}")
    print(f"共 {len(dbs)} 个库")
    if not dbs:
        empty_hint("数据库列表")
        sys.exit(1)


def cmd_tables(svc, args):
    tables = svc.getListTables(args.target) or []
    for t in tables:
        if isinstance(t, dict):
            print(f"{t.get('table', ''):<26}{t.get('tableName', '')}"
                  f"    {t.get('startTime', '')}~{t.get('endTime', '')}")
        else:
            print(t)
    print(f"共 {len(tables)} 张表")
    if not tables:
        empty_hint(f"「{args.target}」下的表")
        sys.exit(1)


def cmd_fields(svc, args):
    fields = svc.getListFields(args.target) or []
    for f in fields:
        if isinstance(f, dict):
            print(f"{f.get('field', ''):<26}{f.get('fieldName', '')}"
                  f"    {f.get('fieldType', '')}")
        else:
            print(f)
    print(f"共 {len(fields)} 个字段")
    if not fields:
        empty_hint(f"「{args.target}」的字段")
        sys.exit(1)


def cmd_preview(svc, args):
    data = svc.preview(args.target)
    if not data:
        empty_hint(f"「{args.target}」的预览数据")
        sys.exit(1)
    print(data)


def cmd_count(svc, args):
    cols = parse_cols(args.cols)
    n = svc.queryCount(cols, args.cond or "", args.table, args.start, args.end)
    n = int(n or 0)
    print(f"命中 {n} 条")
    if n > 200000:
        pages = (n + 199999) // 200000
        print(f"超过 20 万条上限，pull 会自动分 {pages} 页拉取。")
    if n == 0:
        print("预期有数据却为 0 时：先确认条件，再考虑更新 SDK。", file=sys.stderr)
        hint_update()


def cmd_pull(svc, args):
    import pandas as pd

    cols = parse_cols(args.cols)
    table = args.table
    if not table:
        sys.exit("--table 必填")

    key = None
    if not args.no_cache:
        key = cache_key(args, args.page_size)
        cached = read_cache(key)
        if cached is not None:
            print(f"命中缓存（30 分钟内同条件）：{len(cached)} 行，加 --no-cache 可强制重查。")
            if args.out:
                cached.to_csv(args.out, index=False, encoding="utf-8-sig")
                print(f"已导出：{args.out}")
            return

    frames = []
    for page in range(max(1, args.pages)):
        offset = page * args.page_size
        cond = (args.cond or "").strip()
        cond_page = f"{cond} limit {offset},{args.page_size}".strip()
        df = svc.query_df(cols, cond_page, table, args.start, args.end)
        if df is None or getattr(df, "empty", True):
            break
        frames.append(df)
        print(f"第 {page + 1} 页：{len(df)} 行（累计 {sum(len(f) for f in frames)}）")
        if len(df) < args.page_size:
            break

    if not frames:
        print("没有取到数据。常见原因：本校未购买该表、条件不匹配、或 30 分钟内跑过同一条件（换条件或加 --no-cache）。")
        hint_update()
        return

    total = pd.concat(frames, ignore_index=True)
    print(f"合计 {len(total)} 行 × {len(total.columns)} 列")
    print(total.head(args.head).to_string())

    if args.out:
        total.to_csv(args.out, index=False, encoding="utf-8-sig")
        print(f"已导出：{args.out}")
    else:
        default = Path.cwd() / f"csmar_{table}_{int(time.time())}.csv"
        total.to_csv(default, index=False, encoding="utf-8-sig")
        print(f"未指定 --out，已存到：{default}")

    if key:
        write_cache(key, total, args)


def hint_update():
    print(
        "如果这条命令以前能用、现在不行，很可能是 SDK 落后于服务端了，更新一次：\n"
        f'  python "{Path(__file__).with_name("update_sdk.py")}"',
        file=sys.stderr,
    )


def empty_hint(what):
    print(f"没有拿到{what}。可能原因：名称写错、本校未购买该项、或 SDK 落后于服务端。",
          file=sys.stderr)
    hint_update()


def main():
    ap = argparse.ArgumentParser(description="CSMAR 取数")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("dbs", help="列出可见数据库")

    for name, text in (("tables", "列出库下的表"), ("fields", "列出字段"),
                       ("preview", "预览若干行")):
        p = sub.add_parser(name, help=text)
        p.add_argument("target", help="库名 / 表名")

    p = sub.add_parser("count", help="只查条数")
    p.add_argument("--table", required=True)
    p.add_argument("--cols", required=True)
    p.add_argument("--cond", default="")
    p.add_argument("--start", default=None)
    p.add_argument("--end", default=None)

    p = sub.add_parser("pull", help="取数（自动分页 + 缓存）")
    p.add_argument("--table", required=True)
    p.add_argument("--cols", required=True)
    p.add_argument("--cond", default="")
    p.add_argument("--start", default=None, help="YYYY-MM-DD")
    p.add_argument("--end", default=None, help="YYYY-MM-DD")
    p.add_argument("--out", default="", help="导出 CSV 路径")
    p.add_argument("--page-size", type=int, default=200000, help="每页条数，上限 20 万")
    p.add_argument("--pages", type=int, default=5)
    p.add_argument("--head", type=int, default=8)
    p.add_argument("--no-cache", action="store_true")
    p.add_argument("--relogin", action="store_true")

    args = ap.parse_args()
    ensure_sdk()
    svc = connect(relogin=getattr(args, "relogin", False))

    try:
        {
            "dbs": cmd_dbs,
            "tables": cmd_tables,
            "fields": cmd_fields,
            "preview": cmd_preview,
            "count": cmd_count,
            "pull": cmd_pull,
        }[args.cmd](svc, args)
    except SystemExit:
        raise
    except Exception as exc:
        print(f"\n执行失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        hint_update()
        sys.exit(1)


if __name__ == "__main__":
    main()
