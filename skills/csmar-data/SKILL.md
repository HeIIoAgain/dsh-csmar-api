---
name: csmar-data
description: |
  用国泰安 CSMAR 官方 Python SDK 取数：装 SDK、体检环境、按 20 万条上限自动分页、
  复用登录态、按 30 分钟规则缓存。用户提到"CSMAR""国泰安""拉 A 股财务数据"
  "上市公司面板""gtarsc""csmarapi"或需要从 CSMAR 导出数据时使用。
---

# CSMAR 数据取数

CSMAR 没有 REST API，只提供 Windows 上的 Python SDK（`csmarapi`）。这个技能把官方 SDK 包成一条稳定的取数链路，并替你处理三个坑：分页上限、条件去重、登录态落盘。

## 前置条件

开工前确认三样，缺一样就跑不通：

| 项 | 怎么确认 | 缺了怎么办 |
|---|---|---|
| SDK | 插件自带 `vendor/csmarapi/`；`~/.csmar/sdk` 装好也行 | 跑一次 `install_sdk.py`（不带参数用内置包） |
| 账号 | 环境变量 `CSMAR_USER` / `CSMAR_PWD` 已设置 | 让用户自己设，**不要索取密码，也不要写进任何文件** |
| 运行环境 | Windows + Python 3.6+ | 官方只支持 Windows，Linux 上直接放弃 |

先跑体检，它会逐条报缺什么：

```bash
python <skill>/scripts/doctor.py
```

用户自备了别的 SDK 包时，用它覆盖内置版本即可：

```bash
python <skill>/scripts/install_sdk.py "D:\下载\csmarapi.rar" --force
```

## 目录约定

所有状态放在 `~/.csmar/`（可用 `CSMAR_HOME` 覆盖）：

```
~/.csmar/
  sdk/csmarapi/       SDK 本体
  token.txt           登录态（3 行：token / lang / belong），换目录会失效
  cache/              查询结果缓存，30 分钟内同条件直接复用
```

`token.txt` 是账号凭证，等同密码。不要打印内容、不要提交进 Git、不要发给别人。

## 工作流

按这个顺序走，每一步的输出决定下一步的参数：

1. **体检** — `doctor.py`，确认 SDK 可导入、依赖齐全、账号能登录。
2. **列库** — `query.py dbs`，看账号可见的数据库（例：113 个）。
3. **列表** — `query.py tables "上市公司基本信息"`，拿到英文表名与时间跨度。
4. **查字段** — `query.py fields STK_LISTEDCOINFOANL`，拿到字段代码（`Symbol`、`ShortName`…）。
5. **试条数** — `query.py count --table … --cols … --cond …`，超过 20 万就先别拉。
6. **取数** — `query.py pull …`，自动分页并落 CSV。

字段名一律用英文代码。中文名（"股票代码"）只用于展示，拿去查询会报"所查询的数据表不存在"。

## 脚本

路径相对技能根目录，`<skill>` 指本技能的资源目录。

```bash
# 安装 SDK（支持 zip / rar / 已解压目录）
python <skill>/scripts/install_sdk.py "D:\下载\csmarapi.rar"

# 更新 SDK：不要事先判断有没有新版，取数失败时再跑
python <skill>/scripts/update_sdk.py

# 体检（加 --deep 会真的登录一次并列举数据库）
python <skill>/scripts/doctor.py --deep

# 探索
python <skill>/scripts/query.py dbs
python <skill>/scripts/query.py tables "上市公司基本信息"
python <skill>/scripts/query.py fields STK_LISTEDCOINFOANL
python <skill>/scripts/query.py preview STK_LISTEDCOINFOANL

# 取数
python <skill>/scripts/query.py count --table STK_LISTEDCOINFOANL \
  --cols Symbol,EndDate --cond "EndDate='2024-12-31'"

python <skill>/scripts/query.py pull --table STK_LISTEDCOINFOANL \
  --cols Symbol,ShortName,EndDate,IndustryName \
  --cond "EndDate>='2020-12-31'" \
  --start 2020-01-01 --end 2024-12-31 \
  --out listed.csv
```

`pull` 会在超过 20 万条时自动按 `limit 起点,200000` 续拉，默认最多 5 页（`--pages` 可调，`--page-size` 改每页条数）。

## 硬限制

| 限制 | 表现 | 脚本怎么处理 |
|---|---|---|
| 单次 ≤ 20 万条 | 超出报错或截断 | `pull` 自动分页拼接 |
| 同一条件 30 分钟内只能执行一次 | 第二次直接失败 | 结果写 `cache/`，30 分钟内同条件直接读缓存；`--no-cache` 强制重查 |
| 仅 Windows | 导入即失败 | `doctor.py` 会先拦下 |
| 登录态跟目录走 | 换目录后"账号已下线" | 统一在 `~/.csmar` 下运行 |

## 常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| 以前能取数，现在突然全失败 | SDK 落后于服务端 | 跑 `update_sdk.py`，再 `doctor.py --deep` |
| `No module named 'csmarapi'` | SDK 没装 / 装错层级 | 跑 `install_sdk.py` |
| `账号已下线，请重新登录` | token 过期或被顶号 | 重跑 `doctor.py --deep` 重新登录 |
| `The table you are querying does not exist` | 用了中文表名或库名不对 | `query.py tables <库名>` 取英文表名 |
| 返回空 DataFrame | 本校未购该表 / 30 分钟内重复条件 | 换表或看缓存 |
| 中文乱码 | `lang` 传了 int | SDK 内部已固定字符串，不要手改 |

## 合规

- 只取本校账号有权限的数据，不绕过任何鉴权。
- 不批量下载全文型内容；CSMAR 是结构化数据，按研究需要取变量即可。
- 用户账号密码只经环境变量传递；报告里不要回显。
- 插件内置的 SDK 副本来自厂商，版权归深圳希施玛数据科技有限公司；若厂商要求下架，删掉 `vendor/` 即可退回"自备 SDK"模式，功能不受影响。
- 真正敏感的是 `~/.csmar/token.txt`：等同账号凭证，绝不打包、打印或外传。
