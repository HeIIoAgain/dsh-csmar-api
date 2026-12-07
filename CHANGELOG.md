# Changelog

本文件格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-12-07

首个公开版本：把国泰安 CSMAR 的 Python SDK 包成可复用的 DSH 插件与技能。

### Added

- **插件外壳**：`package.json`（`dsh.bundle.patch`）、`cordis.patch.yml`、`index.js`，
  零依赖、无构建步骤，安装后向 `ctx.skills` 注册 `csmar-data`。
- **技能 `csmar-data`**：`SKILL.md` 定义取数工作流（体检 → 列库 → 列表 → 查字段 → 试条数 → 取数），
  以及 20 万条上限、30 分钟同条件限流、Windows 限制的处理方式。
- **`scripts/query.py`**：`dbs` / `tables` / `fields` / `preview` / `count` / `pull` 六个子命令；
  `pull` 自动按 `limit 起点,200000` 分页拼接，并按条件哈希缓存 30 分钟（`--no-cache` 可绕过）。
- **`scripts/install_sdk.py`**：从内置副本、zip、rar 或已解压目录安装 SDK，自动处理多套一层目录的情况；
  拒绝含绝对路径或 `..` 的可疑压缩包条目。
- **`scripts/doctor.py`**：体检 Python 版本、操作系统、SDK 位置与版本、依赖、
  账号环境变量、`token.txt` 残留；`--deep` 会真实登录并列库以验证权限。
- **`scripts/update_sdk.py`**：一键下载官方当前包并覆盖安装，打印更新前后版本；
  不做「有没有新版」的预判，取数失败时才更新。
- **`vendor/csmarapi/`**：CSMAR-PYTHON SDK 1.0.2 原样副本（含 `NOTICE.md`、`SOURCE.json`，
  记录官方地址、版本、字节数与 SHA-256），装上即可用。
- **`skills/csmar-data/references/`**：接口参考、限制与错误对照、常用表名与字段。
- **工程化**：中文/英文 README、MIT LICENSE、NOTICE（说明第三方代码范围）、
  贡献指南、安全策略、CHANGELOG、`.editorconfig`、`.gitignore`（挡 `token.txt`、`.csmar/`、取数产物）、
  CI（Python 3.10/3.11/3.12 + Node 20/22）、dependabot、GitHub 协作模板。
- **测试**：离线单元测试覆盖分页拼接、缓存过期、列解析、SDK 安装解包、技能文件引用完整性，
  以及 Node 侧插件契约（注册的 provider 能否列出并读取 `csmar-data`）。

### Notes

- 仓库名 `dsh-csmar-api` 指「取数客户端」；CSMAR 本身没有公开 REST API，走的是官方 Python SDK。
- 插件包名保持 `dsh-csmar`，技能名保持 `csmar-data`，与 DSH 生态其他仓库的命名习惯一致。
- `vendor/` 内为厂商代码，不属于本仓库 MIT 许可范围；如需下架，删除该目录即可。

[1.0.0]: https://github.com/HeIIoAgain/dsh-csmar-api/releases/tag/v1.0.0
