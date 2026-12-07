# vendor/csmarapi —— 厂商 SDK 副本

本目录是 **CSMAR-PYTHON SDK 1.0.2** 的原始文件副本，随插件一起分发是为了让同学装上即可用，省掉"先找包"这一步。

| 项 | 说明 |
|---|---|
| 版本 | 1.0.2（见 `config.ini` 的 `conf.version`） |
| 文件 | `CsmarService.py`、`ReportUtil.py`、`UrlUtil.py`、`__init__.py`、`config.ini` |
| 版权 | 归 **深圳希施玛数据科技有限公司**（CSMAR / 国泰安）所有，不在本插件 MIT 许可范围内 |
| 来源 | 官方静态地址 `https://data.csmar.com/static/packages/domestic/Python/csmarapi.rar`（无需登录，HTTP 200，32,160 字节） |
| 校验 | SHA-256 `BC03F77F7F853A02EC2A279B6D8EF8059D459D72791BB7918919CB51F4E15271`，与本目录源码解压结果一致 |

下载地址是公开的，任何人可以直接复核这个哈希。`static/packages/` 的目录列表被服务端关闭（403），只能按确切路径取文件。

## 注意

- 这份代码只做客户端逻辑：发 HTTP/WebSocket 请求、解析返回。**它不含账号、token、许可文件**，数据权限始终由使用者自己的账号在服务端校验。
- 包内没有附带 LICENSE 文本，公开可下载不等于厂商明确授权再分发；本副本按"官方公开资源"引用，并标明出处与哈希，便于追溯。
- 如果厂商提出异议，删除本目录即可；插件会退回"让使用者自己提供 SDK 包"的模式，功能不受影响。
- 每次登录生成的 `token.txt` **不在**本目录，位于 `~/.csmar/token.txt`，那才是凭证，不要一起打包。
