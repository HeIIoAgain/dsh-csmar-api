# 贡献指南

提 issue / PR 之前先看一遍这份，能省掉一轮来回。

## 环境

| 依赖 | 版本 | 用途 |
|---|---|---|
| Python | 3.10 / 3.11 / 3.12 | 技能脚本与测试（CI 跑这三档） |
| Node.js | 20 / 22 | 插件入口 `index.js` 与 Node 侧测试（CI 跑这两档） |
| pandas | 2.x 或 3.x | `query.py pull` 拼接结果用；测试也用它 |

> 真正取数只能在 **Windows** 上跑（厂商 SDK 限制），但测试、CI、插件加载在三平台都能跑。

## 装依赖并跑测试

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v

node --check index.js
node --test tests/bundle.test.mjs
```

`python -m unittest` 会把 `tests/` 下的全部用例跑一遍，正常情况下应当全绿。

## 目录与职责

```
index.js                              插件入口：把 skills/*/SKILL.md 注册到 ctx.skills
cordis.patch.yml                      bundle 补丁：声明本插件要注入的条目
skills/csmar-data/SKILL.md            技能正文（Agent 读它做事）
skills/csmar-data/scripts/            query / install_sdk / doctor / update_sdk
skills/csmar-data/references/         接口、限制、表名字段速查
vendor/csmarapi/                      厂商 SDK 副本，**不要改**
```

- `vendor/` 下的文件与官方归档逐字节一致，任何格式化、改名、改行尾都会让 `vendor/SOURCE.json`
  里的 SHA-256 对不上，所以提 PR 时请勿触碰。
- `skills/csmar-data/scripts/` 下的脚本必须保持**只依赖标准库 + pandas**，
  不要引入新的第三方依赖——使用者是拿它去别人的机器上跑取数的。

## 提交信息

用 Conventional Commits，类型与仓库现有历史保持一致：

```
feat: 新增 xxx 子命令
fix: 修复分页在整页边界少拉一页
docs: README 补充 SDK 下载地址
test: 补缓存过期的用例
chore: 升级 CI 里的 actions/setup-python
```

- 标题用中文或英文都行，一句话说清做了什么；
- 正文写「为什么」，不写「改了哪几行」——diff 已经说明了；
- 破坏性变更在类型后加 `!`，并在正文写迁移方式。

## 版本与发版

- 版本号在 `package.json` 的 `version`，遵循 SemVer；
- 打 tag 前先更新 `CHANGELOG.md`，tag 格式 `vX.Y.Z`，与该字段一致；
- Release 正文从 `CHANGELOG.md` 对应段落复制。

## 不要提交

- `token.txt`、`.csmar/`、任何账号密码或 `CSMAR_USER` / `CSMAR_PWD` 的真实值；
- 真实取数产物（`*.csv` 已在 `.gitignore` 中）；
- `vendor/csmarapi/` 的任何改动。

## 报告问题

- 取数报错请附 `python skills/csmar-data/scripts/doctor.py --deep` 的输出（**先把账号、密码、token 打码**）；
- 插件加载问题请附 DSH 版本、Node 版本与报错栈；
- 安全问题请走 [SECURITY.md](SECURITY.md)，不要开 public issue。
