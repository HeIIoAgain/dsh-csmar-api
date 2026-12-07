# dsh-csmar-api

A DeepSeek Harness plugin that turns CSMAR (Guotai'an, a Chinese listed-company / financial database)
into a one-sentence data pull: **install it, ask the agent, get a CSV**.

[![CI](https://github.com/HeIIoAgain/dsh-csmar-api/actions/workflows/ci.yml/badge.svg)](https://github.com/HeIIoAgain/dsh-csmar-api/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Node](https://img.shields.io/badge/node-%E2%89%A520-339933)](package.json)
[![DSH](https://img.shields.io/badge/DSH-plugin%20%2B%20skill-4da3ff)](https://github.com/HeIIoAgain/dsh-csmar-api)

English | [简体中文](README.md)

## The problem

CSMAR has no public REST API — only a Python SDK that runs on Windows, with a set of hard limits that are
easy to miss and expensive to hit:

- **200,000 rows per request**. Go over and the call fails or silently truncates.
- **One execution per query condition per 30 minutes**. A second identical query is rejected.
- **Login state lives in `token.txt` in the current working directory**. `cd` somewhere else and you look "logged out".
- **Table names must be English codes** (`STK_LISTEDCOINFOANL`); Chinese display names return "table does not exist".

So pulling a 2020–2024 panel by hand means writing your own pagination loop, remembering which conditions you
already ran, and always running from the same directory. This plugin bakes those rules into scripts and wraps them
as a skill: say **"pull the 2020–2024 annual listed-company table with csmar-data"** and the agent lists databases,
lists tables, inspects fields, counts rows, slices at 200k and writes a CSV.

> The `api` in the repository name means "data client". CSMAR itself exposes no public REST API; this calls the
> official Python SDK (`csmarapi`). It is not web scraping and not a third-party HTTP endpoint.

## Scope (what this does not do)

- **No data redistribution**: the repository contains no real query results and never logs in for you. Data access
  is always checked server-side against your own account.
- **No credentials**: no accounts, no passwords, no `token.txt`. `vendor/csmarapi/` holds client code only — no
  license file, no baked-in token.
- **No auth bypass**: no bulk-download workarounds. How many databases you can see is decided by your institution's
  subscription.
- **Windows only for pulling**: the vendor SDK is Windows-only. Linux/macOS can run the tests and load the plugin,
  but cannot query.
- **No research for you**: this fetches and writes files. Definitions, cleaning and regressions are out of scope.

## Features

| Feature | So what |
|---|---|
| **Automatic pagination** | `pull` continues with `limit offset,200000`, so hitting the row cap does not truncate your panel |
| **30-minute cache** | A repeated identical query reads the local cache instead of tripping the server-side rate rule |
| **Centralised login state** | Everything lives in `~/.csmar/`; changing directory no longer logs you out, and there is exactly one `token.txt` to protect |
| **Bundled SDK copy** | `vendor/csmarapi/` is a byte-identical copy of the official 1.0.2 build (origin and SHA-256 in `vendor/SOURCE.json`) — install and go |
| **One-command update** | `update_sdk.py` downloads the current official package, reinstalls it and prints before/after versions |
| **Health check first** | `doctor.py` reports SDK location and version, missing dependencies, account env vars and stale token files — instead of an obscure failure later |
| **Errors carry the next step** | Empty results, stale SDK and expired tokens each print the command to run next |
| **Three cheat sheets** | `references/` covers endpoints, limits/errors, and the common tables and fields |

## Install

### Option 1: clone and add as a local plugin (recommended)

```bash
git clone https://github.com/HeIIoAgain/dsh-csmar-api.git ~/dsh-csmar-api
```

In DSH open **Plugins → Add local plugin** and pick the cloned directory. Start a new session and `csmar-data`
shows up in the skill list.

### Option 2: let the agent install it

Ask the agent to call `plugin_manager`'s `install_bundle` on that directory (or on the unpacked zip).

### Then run the health check

```powershell
# Install the SDK (no argument = use the bundled vendor/csmarapi/)
python skills\csmar-data\scripts\install_sdk.py

# Set your account, in your own terminal only
$env:CSMAR_USER = "your-account"
$env:CSMAR_PWD  = "your-password"

# Health check; --deep logs in once and lists databases to prove access
python skills\csmar-data\scripts\doctor.py --deep
```

Requirements: **Windows** and **Python 3.10+** (the vendor SDK supports 3.6+, but this repository's scripts and
tests are validated on 3.10+). If you already have an SDK archive:
`python skills\csmar-data\scripts\install_sdk.py "D:\downloads\csmarapi.rar" --force`.

## Usage

### 1. Ask the agent

Tell it what you need, for example:

> Use csmar-data to pull the 2020–2024 annual listed-company table and export it to the workspace

The agent follows `SKILL.md`: health check → databases → tables → fields → row count → pull.

### 2. Use the CLI directly

```powershell
# Explore: visible databases, tables in a database, fields in a table
python skills\csmar-data\scripts\query.py dbs
python skills\csmar-data\scripts\query.py tables "上市公司基本信息"
python skills\csmar-data\scripts\query.py fields STK_LISTEDCOINFOANL
python skills\csmar-data\scripts\query.py preview STK_LISTEDCOINFOANL

# Count first: do not pull blind when you are over 200k rows
python skills\csmar-data\scripts\query.py count --table STK_LISTEDCOINFOANL `
  --cols Symbol,EndDate --cond "EndDate='2024-12-31'"

# Pull: pagination and the 30-minute cache are automatic
python skills\csmar-data\scripts\query.py pull --table STK_LISTEDCOINFOANL `
  --cols Symbol,ShortName,EndDate,IndustryName `
  --cond "EndDate>='2020-12-31'" `
  --start 2020-01-01 --end 2024-12-31 `
  --out listed.csv
```

Actual `--help` output (Python 3.12):

```text
usage: query.py [-h] {dbs,tables,fields,preview,count,pull} ...

CSMAR 取数

positional arguments:
  {dbs,tables,fields,preview,count,pull}
    dbs                 列出可见数据库
    tables              列出库下的表
    fields              列出字段
    preview             预览若干行
    count               只查条数
    pull                取数（自动分页 + 缓存）
```

### 3. What the health check looks like

Real output **before the SDK is installed** (these two `[FAIL]` lines become `[ ok ]` afterwards):

```text
==============================================================
CSMAR 环境体检
==============================================================
[ ok ] Python 3.12.14
[ ok ] 操作系统 Windows
[FAIL] SDK 位置    未找到 csmarapi/CsmarService.py
      → python install_sdk.py "<SDK 压缩包或目录>"
[ ok ] 依赖 pandas    3.0.1
[ ok ] 依赖 urllib3    2.8.0
[ ok ] 依赖 websocket    1.9.2
[ ok ] 依赖 prettytable    3.19.0
[FAIL] 账号环境变量    未配置（有有效 token 时可跳过）
[ -- ] 登录态    ~\.csmar\token.txt 不存在（首次登录后生成）
==============================================================
状态目录：C:\Users\<you>\.csmar
```

### 4. What a pull looks like

`pull` prints per-page row counts, the total shape and the first rows, then writes a UTF-8-BOM CSV that Excel
opens directly:

```text
第 1 页：200000 行（累计 200000）
第 2 页：31204 行（累计 231204）
合计 231204 行 × 4 列
```

> Those numbers are **illustrative**, they show the shape of the output. Real counts depend on your condition and
> subscription; trust the command's own output.

## Configuration

### Environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `CSMAR_USER` | for the first login | none | Account. Set it in your terminal only; never write it to a file or commit it |
| `CSMAR_PWD` | for the first login | none | Password. Same rule |
| `CSMAR_HOME` | no | `~/.csmar` | State directory: `sdk/`, `token.txt`, `cache/` |
| `CSMAR_SDK_PATH` | no | none | Extra directory to look for the SDK in (must contain `csmarapi/CsmarService.py`) |
| `CSMAR_LANG` | no | `"0"` | Response language: `"0"` Chinese / `"1"` English / `"2"` Traditional. Must be a string |

### Common flags

| Flag | Default | Meaning |
|---|---|---|
| `--page-size` | `200000` | Rows per page; do not exceed the server cap |
| `--pages` | `5` | Maximum pages (5 × 200k = 1M rows) |
| `--no-cache` | off | Ignore the 30-minute cache and query again |
| `--relogin` | off | Ignore the existing `token.txt` and log in again |
| `--out` | auto-named | Output path; otherwise `csmar_<table>_<timestamp>.csv` |

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Success (including a cache hit) |
| `1` | Failure: SDK missing, no login state, wrong table name, empty result, network or permission error |

Failures print the next command to run, and empty results also hint that the table may not be subscribed or that
the same condition ran within the last 30 minutes.

## Platform support

| Capability | Windows | Linux | macOS |
|---|---|---|---|
| Pulling data (`query.py`, `doctor.py --deep`) | ✅ | ❌ vendor SDK is Windows-only | ❌ |
| Install / update the SDK | ✅ | can unpack, cannot query | same |
| Load the plugin, run tests, CI | ✅ | ✅ | ✅ |

## Layout

```text
index.js / package.json / cordis.patch.yml   plugin manifest and skill registration
skills/csmar-data/
  SKILL.md                                   the skill body the agent follows
  scripts/query.py                           dbs / tables / fields / preview / count / pull
  scripts/install_sdk.py                     install the SDK (bundled copy / zip / rar / directory)
  scripts/doctor.py                          health check (--deep really logs in)
  scripts/update_sdk.py                      download the current official package and reinstall
  references/                                endpoints, limits and errors, common tables
vendor/csmarapi/                             byte-identical copy of SDK 1.0.2 (third-party code)
vendor/NOTICE.md  vendor/SOURCE.json         origin, version, SHA-256
tests/                                       offline tests (Python + Node)
docs/DETAIL.md                               longer description shown on the plugin page
```

## License

The plugin and skill code in this repository is **MIT**, see [LICENSE](LICENSE).

`vendor/csmarapi/` is third-party code and is **not** covered by MIT: copyright belongs to Shenzhen CSMAR Data
Technology Co., Ltd. (CSMAR / Guotai'an). It comes from the official static URL
`https://data.csmar.com/static/packages/domestic/Python/csmarapi.rar` (downloadable without login), and this copy
is byte-identical to that archive's contents. Hash and removal instructions are in
[vendor/NOTICE.md](vendor/NOTICE.md) and [NOTICE](NOTICE).

If your institution does not allow redistributing that SDK, delete `vendor/` — the plugin falls back to
"bring your own SDK" (`install_sdk.py <path>` or `update_sdk.py`) with no loss of functionality.

## Troubleshooting

- Check `skills/csmar-data/references/limits-and-errors.md` first: logged out, table not found, empty result,
  mojibake are all covered there.
- Then run `doctor.py --deep`; it names most problems directly.
- Still stuck: open an issue with the redacted health-check output (see the
  [issue template](.github/ISSUE_TEMPLATE/bug_report.yml)).
- Security issues: follow [SECURITY.md](SECURITY.md) and report privately.
