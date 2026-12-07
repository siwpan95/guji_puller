# magazines · 期刊/杂志刊级题录索引（P2-A 试点）

只索引 OpenAlex Sources 的**刊级元数据**（刊名 / ISSN / 出版方 / 国家 / 作品数 / 来源链接），
**不入库文章正文、不下载 PDF、不做 OCR**。

## 来源选择说明

- 首选调研对象「全国报刊索引」本机 urllib 直连实测 **HTTP 412 Precondition Failed**，
  浏览器/服务端通道可读但本地不可复现，故不纳入自动链路；后续可做浏览器路线专项。
- 本试点采用 **OpenAlex Sources API**：<https://api.openalex.org/sources>
  - 本机实测 `search=Chinese literature&filter=type:journal` 返回 33 个来源，接口 200。
  - 题录元数据不是全文；许可边界按 OpenAlex 服务条款与来源站自身条款处理。

## 用法

```bash
python magazines/pull.py fetch --limit 20
python magazines/pull.py verify
python index.py build
```

## 维度落位

`content_type=MAGAZINE`、`channel=JSON_API`、`rights=UNKNOWN`、`access=PUBLIC_METADATA`、`granularity=BOOK`。

`granularity=BOOK` 表示**刊级记录**（一个刊名一条），不是单篇文章；这是当前来源能稳定提供的粒度。

## 数据纪律

- 索引记录禁止 `body/text/content/fulltext/article_text` 键。
- 不抓文章列表、不抓全文、不抓影印图像。
- 本仓 `magazines/` 只允许 README / manifest / pull.py / index.json；测试样本可保留。
