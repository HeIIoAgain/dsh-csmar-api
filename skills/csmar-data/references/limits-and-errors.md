# 限制与错误

## 四条硬限制（官方文档原文）

| 限制 | 后果 | 技能里的处理 |
|---|---|---|
| 单次最多 20 万条 | 超了报错或静默截断 | `pull` 自动拼 `limit 起点,200000` 续拉 |
| 同一条件 30 分钟内只准执行一次 | 第二次直接失败 | 结果按条件哈希缓存 30 分钟，`--no-cache` 可强查 |
| 仅 Windows | Linux 导入即失败 | `doctor.py` 先拦 |
| 大表要走打包通道 | `query` 拉不动 | 用 `getPackResultExt` → `unzipSingle` → `loadData` |

"同一条件"指 `condition + startTime + endTime` 三者完全相同，分页时 `limit` 偏移不同算不同条件，所以能翻页。

## 错误对照

| 现象 | 原因 | 处理 |
|---|---|---|
| `No module named 'csmarapi'` | SDK 没装或层级错 | `install_sdk.py` |
| `账号已下线，请重新登录` | token 过期 / 被顶号 / 换了工作目录 | `doctor.py --deep` 重登 |
| `The table you are querying does not exist` | 用了中文表名 | 先 `tables <库>` 取英文表名 |
| 返回空 DataFrame 且无报错 | 没买该表 / 30 分钟内重复条件 | 换表；或等 30 分钟；或看缓存 |
| 登录成功但所有库都空 | 账号没有接口权限 | 找客户经理开通 |
| 中文乱码 | `lang` 传了 int | 传字符串 `"0"/"1"/"2"` |

## token.txt 的坑

SDK 把登录态写在**进程当前目录**的 `token.txt`，共 3 行：token / lang / belong。

- 换工作目录 = 换一个 token 文件 = 看起来像"掉线"；
- 登录失败也会写文件，留下首行为空的残留，必须判空而不是判文件存在；
- 本技能统一在 `~/.csmar` 下运行，所以只有一个 token 文件。

token 等同密码：不要打印、不要提交、不要外传。
