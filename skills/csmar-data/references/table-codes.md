# 常用库与表名

CSMAR 的表名是英文代码，中文名只是展示。库的可见范围由学校订阅决定，**不同学校的清单不一样**，所以先跑 `query.py dbs` 看自己账号里有什么。

## 已验证示例（内蒙古财经大学账号）

库：`上市公司基本信息`
表：

| 表名 | 中文 | 时间跨度 |
|---|---|---|
| `STK_LISTEDCOINFOANL` | 上市公司基本信息年度表 | 2000-12-31 ~ 2025-12-31 |
| `STK_LISTEDCOINFOCHG` | 上市公司基本信息变更表 | 1990-12-10 ~ 2026-12-31 |
| `STK_INDUSTRYCLASS` | 上市公司行业分类表 | 1990-12-10 ~ 2026-12-08 |
| `STK_CompanyStaff` | 上市公司人员结构表 | 2006-12-31 ~ 2025-12-31 |

`STK_LISTEDCOINFOANL` 的常用字段：

| 字段 | 含义 | 类型 |
|---|---|---|
| `Symbol` | 股票代码 | varchar |
| `ShortName` | 股票简称 | varchar |
| `EndDate` | 统计截止日期 | varchar |
| `IndustryName` / `IndustryCode` | 行业名称 / 代码 | varchar |
| `SecurityID` / `ListedCoID` | 证券 ID / 公司 ID | decimal |
| `OfficeAddress` | 办公地址 | varchar |
| `UnifiedSocialCreditCode` | 统一社会信用代码 | varchar |

## 官方文档里的示例表

`FS_Combas`（合并资产负债表）是厂商文档的固定示例，字段形如：

```text
Stkcd, ShortName, Accper, Typrep, A001000000
```

`Typrep='A'` 表示合并报表，`'B'` 表示母公司报表。**该表是否在本校订阅内，要用 `query.py fields FS_Combas` 自己验一下**——官方示例不代表你的账号能取。

## 怎么自己找

```bash
query.py dbs                          # 113 个库里挑
query.py tables "上市公司研发创新"      # 看表名、时间跨度
query.py fields STK_XXX               # 看字段代码
query.py count --table STK_XXX --cols Symbol,EndDate --cond "EndDate='2024-12-31'"
```

`tables` 输出的第一列就是查询要用的英文表名，第二列中文名只供人看。
