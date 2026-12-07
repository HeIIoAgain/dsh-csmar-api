# 安全策略

## 这份仓库里有什么、没有什么

| 有 | 没有 |
|---|---|
| 插件与技能代码、测试、文档 | 任何 CSMAR 账号、密码 |
| `vendor/csmarapi/` 厂商 SDK 副本 | 登录后生成的 `token.txt` |
| `vendor/SOURCE.json`（官方地址与 SHA-256） | 任何真实取数结果 |

`vendor/csmarapi/` 里没有许可文件、机器码或预置凭证；数据权限由使用者自己的账号在服务端校验。
`token.txt` 只在运行时生成在 `~/.csmar/`（可用 `CSMAR_HOME` 覆盖），已在 `.gitignore` 中挡掉。

## 账号与凭证的处理约定

- 账号只经环境变量 `CSMAR_USER` / `CSMAR_PWD` 传入，不落盘、不回显、不写进命令行历史以外的地方；
- `token.txt` 等同密码：3 行（token / lang / belong），不要打印、不要截图、不要贴进 issue；
- 提 issue 时请先把 `doctor.py --deep` 输出里的账号、token 打码。

## 已知的取舍（不是漏洞，但需要你知道）

1. **`update_sdk.py` 关闭了 TLS 证书校验**（`ssl.CERT_NONE`）：厂商静态站点证书链不完整，
   开启校验会直接下载失败。代价是下载链路理论上可被中间人替换。
   缓解方式：先用 `vendor/SOURCE.json` 里记录的 SHA-256 核对下载到的归档，再安装；
   对安全要求高时，改为自行从官网下载、再用 `install_sdk.py <本地路径>` 安装。
2. **`install_sdk.py` 会解压第三方归档**：已拒绝含绝对路径或 `..` 的条目（Zip Slip），
   但归档内容本身未做签名校验——它来自厂商官方地址，不是本仓库能担保的。
3. **技能会执行你给的查询条件**：`condition` 原样交给厂商 SDK，注入风险由服务端承担；
   本仓库不做 SQL 解析，也不包装条件。

## 报告漏洞

请不要开 public issue。通过以下任一方式私下联系维护者：

- GitHub 上对该仓库发起 [Private vulnerability report](https://github.com/HeIIoAgain/dsh-csmar-api/security/advisories/new)；
- 或在仓库 Discussions / issue 里只写「有安全问题，需要私下沟通」，不写细节。

请提供：影响版本（`package.json` 的 `version` 或 commit）、复现步骤、影响面（是否泄露凭证 / 是否能任意读写）、
以及你能接受的公开时间。维护者会在 7 天内回应。

## 支持范围

只对 `main` 分支的最新版本提供修复。厂商 SDK 本身的问题（登录、权限、限流、数据口径）请找 CSMAR
客户经理或学校图书馆，本仓库只能给出 `doctor.py` 的诊断结果，不代为处理账号侧问题。
