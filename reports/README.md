# reports · 报告 / 白皮书题录索引（P2-B 试点）

只索引 OpenAlex Works 中 `type:report` 的**题录 + 合法 OA 链接**，不下载 PDF、不入库全文。

## 来源选择说明

- 原计划「百科/工具书」：本机实测 `zh.wikipedia.org` API 超时、
  `www.wikidata.org` API 连接重置，不可复现，故不纳入自动链路。
- 改用 **OpenAlex Works API**：<https://api.openalex.org/works>
  - 本机实测 `filter=type:report,open_access.is_oa:true&search=China` 返回 **HTTP 200**，
    命中 111,568 条（2026-12-07）。
  - 取 50 条做题录样本；`type` 字段原样保留，便于区分研究报告 / 工作论文 / 机构报告。

## 用法

```bash
python reports/pull.py fetch --limit 50
python reports/pull.py verify
python index.py build
```

## 维度落位

`content_type=REPORT`、`channel=JSON_API`、`rights=OA`、`access=PUBLIC_OA_LINK_ONLY`、`granularity=ARTICLE`。

## 数据纪律

- 不抓 PDF、不抓正文，不保存 `abstract_inverted_index`。
- 索引记录禁止 `body/text/content/fulltext/report_text` 键。
- 本仓 `reports/` 只允许 README / manifest / pull.py / index.json；测试样本可保留。
