# CSMAR SDK 接口参考

来源：厂商《CSMAR-PYTHON 接口文档》+ 实测 `config.ini`（版本 1.0.2）。

## 端点（config.ini）

| 用途 | 地址 |
|---|---|
| 登录 | `https://data.csmar.com/api/csmar-main/login` |
| 库列表 | `.../csmar-main/python/listDbs` |
| 表列表 | `.../csmar-main/python/listTables` |
| 字段列表 | `.../csmar-main/python/listFields` |
| 预览 | `.../csmar-main/python/preview` |
| 取数 | `https://data.csmar.com/api/csmar-single/pythonQuery/query` |
| 条数 | `.../csmar-single/pythonQuery/getDataCount` |
| 打包下载 | `.../csmar-main/python/pack`、`/getPackResult` |
| websocket | `wss://data.csmar.com/ws` |

登录报文其实是：

```python
{'account': ..., 'force': '1', 'pwd': ..., 'clientType': '5', 'version': '1.0.2'}
# headers: {'Content-Type': 'application/json', 'lang': '0', 'belong': '0'}
```

成功条件是 `code == 0`（不是 200）。之后所有请求靠 `token.txt` 里的 3 行做鉴权。

## 函数

| 函数 | 说明 |
|---|---|
| `login(account, pwd, lang)` | `lang`：`"0"` 中文 / `"1"` 英文 / `"2"` 繁体。成功后把 token 写进**当前目录**的 `token.txt` |
| `getListDbs()` | → `[{'databaseName': 'EVA专题', 'startTime': '', 'endTime': ''}, ...]` |
| `getListTables(db)` | → `[{'table': 'STK_LISTEDCOINFOANL', 'tableName': '上市公司基本信息年度表', 'startTime': '2000-12-31', 'endTime': '2025-12-31'}, ...]` |
| `getListFields(table)` | → `[{'field': 'Symbol', 'fieldName': '股票代码', 'fieldType': 'varchar', 'ableNull': 'NO', 'fieldKey': 'Code'}, ...]` |
| `preview(table)` | 预览若干行 |
| `queryCount(columns, condition, table, startTime, endTime)` | 条数；`startTime/endTime` 可省略 |
| `query(...)` | 返回 JSON 列表 |
| `query_df(...)` | 返回 DataFrame |
| `getPackResultExt(...)` / `unzipSingle(path)` / `loadData(path, count)` | 大数据量走打包：下载到 `C:\csmardata\zip\`，解压到 `C:\csmardata\<id>\`，再读 CSV |

## condition 语法

类 SQL，但**不支持 `order by`**（服务端已有默认排序）。常用写法：

```text
Stkcd='000001'
Stkcd like'3%'
EndDate>='2020-12-31' and Typrep='A'
EndDate='2024-12-31' limit 0,200000
```

注意 `like` 后面不写空格（官方示例如此）。分页就靠 `limit 起点,条数`。
