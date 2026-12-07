# dsh-csmar-api

把国泰安（CSMAR）数据库的取数流程做成 DeepSeek Harness 插件：**装上、说一句话、拿 CSV**。

[![CI](https://github.com/HeIIoAgain/dsh-csmar-api/actions/workflows/ci.yml/badge.svg)](https://github.com/HeIIoAgain/dsh-csmar-api/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Node](https://img.shields.io/badge/node-%E2%89%A520-339933)](package.json)
[![DSH](https://img.shields.io/badge/DSH-plugin%20%2B%20skill-4da3ff)](https://github.com/HeIIoAgain/dsh-csmar-api)

[English](README.en.md) | 简体中文

## 它解决什么问题

CSMAR 没有公开的 REST API，只给一个跑在 Windows 上的 Python SDK。而这份 SDK 有四条不写在显眼处的硬限制，
每一条都能让人在半夜白跑一次批处理：

- 单次最多返 **20 万条**，超了报错或静默截断；
- 同一个查询条件 **30 分钟内只准执行一次**，第二次直接失败；
- 登录态写在**当前目录**的 `token.txt` 里，换个目录就"账号已下线"；
- 表名必须是英文代码（`STK_LISTEDCOINFOANL`），中文名拿去查会报"数据表不存在"。

结果是：拉一个 2020–2024 年的面板，你要手写分页循环、自己记哪些条件跑过、每次先 `cd` 到固定目录。
本插件把这些规则固化进脚本，然后做成可复用的技能——**你对 Agent 说「用 csmar-data 取 2020–2024 年 A 股上市公司基本信息年度表」**，
它会自己列库、列表、查字段、试条数、按 20 万条切片、把结果落成 CSV。

> 仓库名里的 `api` 指的是「取数客户端 / 接口封装」。CSMAR 本身没有公开 REST API，
> 这里调的是官方 Python SDK（`csmarapi`），不是网页抓取，也不是某个第三方 HTTP 接口。

## 边界（不做什么）

- **不分发数据**：仓库里没有一行真实取数结果，也不代你登录；数据权限始终由你自己的账号在服务端校验。
- **不含凭证**：没有账号、密码、`token.txt`。`vendor/csmarapi/` 里只有客户端逻辑，没有许可文件或预置 token。
- **不绕过鉴权**：不做批量下载的规避设计，能看多少库取决于你所在机构的订阅。
- **不只支持全平台**：取数只能在 Windows 上跑（厂商 SDK 限制）。Linux / macOS 可以跑测试与加载插件，但取不了数。
- **不替你做研究**：这里只负责把数据取回来并落盘，口径、清洗、回归都不在本仓库范围内。

## 特性

| 特性 | 所以呢 |
|---|---|
| **分页自动拼接** | `pull` 按 `limit 起点,200000` 续拉，命中 20 万上限也不会被截断，不用自己写循环 |
| **30 分钟缓存** | 同条件第二次查询直接读本地缓存，不会撞上服务端的「同条件只准执行一次」 |
| **登录态集中** | 所有状态固定在 `~/.csmar/`，换工作目录不再"掉线"；`token.txt` 只有一个，也就只有一处需要保护 |
| **内置 SDK 副本** | `vendor/csmarapi/` 是官方 1.0.2 的原样副本（来源与 SHA-256 记在 `vendor/SOURCE.json`），装完即跑，不必先找包 |
| **一条命令更新** | `update_sdk.py` 下载官方当前包覆盖安装，并打印更新前后版本；厂商换版不用重新找下载链接 |
| **体检先行** | `doctor.py` 逐条报「SDK 在哪、版本多少、依赖缺哪个、账号配了没、token 是不是空残留」，而不是等到取数时报一句看不懂的错 |
| **报错带下一步** | 空结果、旧版 SDK、token 失效都会提示具体该跑哪条命令，而不是只抛异常 |
| **三份速查** | `references/` 里有接口地址、限制与错误对照、常用表名与字段，Agent 和你都能直接查 |

## 安装

### 方式一：git clone + 添加本地插件（推荐）

```bash
git clone https://github.com/HeIIoAgain/dsh-csmar-api.git ~/dsh-csmar-api
```

然后在 DSH 里打开 **插件 → 添加本地插件**，选中刚克隆的目录。新开一个会话，技能列表里会出现 `csmar-data`。

### 方式二：交给 Agent 装

让 Agent 用 `plugin_manager` 的 `install_bundle` 指向该目录（或直接指向解压后的 zip）。

### 装完先做一次体检

```powershell
# 装 SDK（不带参数 = 用仓库里自带的 vendor/csmarapi/）
python skills\csmar-data\scripts\install_sdk.py

# 设账号（只在自己终端里设，别写进文件）
$env:CSMAR_USER = "你的账号"
$env:CSMAR_PWD  = "你的密码"

# 体检：加 --deep 会真的登录一次并列库，确认权限确实开通
python skills\csmar-data\scripts\doctor.py --deep
```

要求：**Windows** + **Python 3.10 及以上**（SDK 自身支持 3.6+，但本仓库的脚本与测试按 3.10+ 验证）。
有自备的 SDK 包时，第一步换成 `python skills\csmar-data\scripts\install_sdk.py "D:\下载\csmarapi.rar" --force`。

## 用法

### 1. 让 Agent 取数

对 Agent 说清楚要什么，例如：

> 用 csmar-data 取 2020–2024 年 A 股上市公司基本信息年度表，导出到 workspace

Agent 会按 `SKILL.md` 的顺序走：体检 → 列库 → 列表 → 查字段 → 试条数 → 取数。

### 2. 命令行直接用

```powershell
# 探索：账号可见的库、库里的表、表的字段
python skills\csmar-data\scripts\query.py dbs
python skills\csmar-data\scripts\query.py tables "上市公司基本信息"
python skills\csmar-data\scripts\query.py fields STK_LISTEDCOINFOANL
python skills\csmar-data\scripts\query.py preview STK_LISTEDCOINFOANL

# 先试条数：超过 20 万就先别一把梭
python skills\csmar-data\scripts\query.py count --table STK_LISTEDCOINFOANL `
  --cols Symbol,EndDate --cond "EndDate='2024-12-31'"

# 取数：自动分页 + 30 分钟缓存
python skills\csmar-data\scripts\query.py pull --table STK_LISTEDCOINFOANL `
  --cols Symbol,ShortName,EndDate,IndustryName `
  --cond "EndDate>='2020-12-31'" `
  --start 2020-01-01 --end 2024-12-31 `
  --out listed.csv
```

`--help` 的真实输出（Python 3.12）：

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

### 3. 体检输出长什么样

下面是**未装 SDK 时**的真实输出（装了之后这两行 `[FAIL]` 会变成 `[ ok ]`）：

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
状态目录：C:\Users\<你>\.csmar
```

### 4. 取数结果

`pull` 会打印每页行数、合计行列数与前几行，并把完整结果写成 CSV（UTF-8 BOM，Excel 直接打开）：

```text
第 1 页：200000 行（累计 200000）
第 2 页：31204 行（累计 231204）
合计 231204 行 × 4 列
```

> 上面的数字是**示意**，用来展示输出形状；实际行数取决于你的条件与订阅，以命令返回为准。

## 配置

### 环境变量

| 变量 | 必需 | 默认 | 说明 |
|---|---|---|---|
| `CSMAR_USER` | 首次登录时必需 | 无 | 账号。只在本地终端设置，不要写进文件或提交 |
| `CSMAR_PWD` | 首次登录时必需 | 无 | 密码。同上 |
| `CSMAR_HOME` | 否 | `~/.csmar` | 状态目录：`sdk/`、`token.txt`、`cache/` 都在这里 |
| `CSMAR_SDK_PATH` | 否 | 无 | 额外指定 SDK 所在目录（该目录下应有 `csmarapi/CsmarService.py`） |
| `CSMAR_LANG` | 否 | `"0"` | 返回语言：`"0"` 中文 / `"1"` 英文 / `"2"` 繁体。必须传字符串 |

### 常用参数

| 参数 | 默认 | 说明 |
|---|---|---|
| `--page-size` | `200000` | 每页条数，别超过服务端上限 |
| `--pages` | `5` | 最多拉几页（`5 × 20 万 = 100 万条`） |
| `--no-cache` | 关 | 忽略 30 分钟缓存，强制重查 |
| `--relogin` | 关 | 忽略现有 `token.txt`，强制重新登录 |
| `--out` | 自动命名 | 导出路径；不指定则存为 `csmar_<表名>_<时间戳>.csv` |

### 退出码

| 码 | 含义 |
|---|---|
| `0` | 成功（包括"命中缓存"） |
| `1` | 失败：没装 SDK、没登录态、表名不对、条件无结果、网络或权限错误 |

失败时错误信息里会给出下一步该跑的命令；空结果还会提示可能是「本校未购买」或「30 分钟内跑过同一条件」。

## 平台支持

| 能力 | Windows | Linux | macOS |
|---|---|---|---|
| 取数（`query.py` / `doctor.py --deep`） | ✅ | ❌ 厂商 SDK 不支持 | ❌ |
| 安装 / 更新 SDK | ✅ | 可解压，但取不了数 | 同左 |
| 加载插件、跑测试、CI | ✅ | ✅ | ✅ |

## 目录

```text
index.js / package.json / cordis.patch.yml   插件清单与技能注册（把 SKILL.md 注册到 ctx.skills）
skills/csmar-data/
  SKILL.md                                   技能正文，Agent 照着它做事
  scripts/query.py                           dbs / tables / fields / preview / count / pull
  scripts/install_sdk.py                     安装 SDK（内置副本 / zip / rar / 已解压目录）
  scripts/doctor.py                          环境体检（--deep 会真实登录）
  scripts/update_sdk.py                      下载官方当前包并覆盖安装
  references/                                接口参考、限制与错误、常用表名
vendor/csmarapi/                             厂商 SDK 1.0.2 原样副本（第三方代码）
vendor/NOTICE.md  vendor/SOURCE.json         来源、版本、SHA-256
tests/                                       离线测试（Python + Node）
docs/DETAIL.md                               插件页面里的详细说明
```

## 许可

本仓库的插件与技能代码采用 **MIT** 许可，见 [LICENSE](LICENSE)。

`vendor/csmarapi/` 是第三方代码，**不在 MIT 范围内**：版权归深圳希施玛数据科技有限公司（CSMAR / 国泰安）所有。
它来自官方静态地址 `https://data.csmar.com/static/packages/domestic/Python/csmarapi.rar`（无需登录即可下载），
本副本与该归档解压结果逐字节一致，哈希与下架方式见 [vendor/NOTICE.md](vendor/NOTICE.md) 和 [NOTICE](NOTICE)。

如果你所在机构不允许再分发该 SDK，删掉 `vendor/` 目录即可，插件会自动退回「使用者自备 SDK」模式
（`install_sdk.py <本地路径>` 或 `update_sdk.py`），功能不受影响。

## 遇到问题

- 先看 `skills/csmar-data/references/limits-and-errors.md`：账号已下线、表名不存在、空结果、中文乱码都在里面；
- 再跑 `doctor.py --deep`，多数问题它会直接指出来；
- 仍然卡住就开 issue，附上打码后的体检输出（[issue 模板](.github/ISSUE_TEMPLATE/bug_report.yml) 里有说明）；
- 安全问题请按 [SECURITY.md](SECURITY.md) 私下报告，不要开 public issue。
