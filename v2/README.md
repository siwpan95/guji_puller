# v2 · 扩展来源登记与题库索引

本目录回应「维度太窄 / 来源太少」的复盘：在原有四维分类上补齐来源覆盖，**只索引、无正文**。

## 覆盖

- 百科 / 词典：梗百科 `geng8.com`、萌娘百科公开 HTML 条目；百度百科、gengbaike.cn、维基百科、Wikidata 只登记（本机 403 / SSL 失败 / API 超时）。
- 歌词：LRCLIB `/api/v2/search`（无歌词正文）。
- 剧本：IMSDb `/genre/Drama`（只索引剧本名与链接）。
- 论文：arXiv、Crossref 与既有 OpenAlex；Semantic Scholar 匿名 429 只登记。
- 专利：USPTO ODP / PatentsView 需 API key，只登记 + 支持导出文件导入（见 `patents/` 设计说明）。
- 教程 / 仓库：`jdhao.github.io` 与用户榜单 10 个论文阅读 Skill/仓库只登记。

## 来源登记

注册矩阵见 `taxonomy.SOURCE_REGISTRY`，每条带：本机实测状态、通道、权利、粒度、来源 URL。
状态：`ACTIVE`（已落适配器）、`REGISTER_ONLY`（只登记）、`BLOCKED`（本机不可复现）。

## 用法

```bash
python v2/pull.py fetch --limit 50
python v2/pull.py verify
python index.py build
```

`v2/index.json` 含题录与来源登记记录；禁止 `body/text/content/fulltext/lyrics/script_text/entry_text/abstract/summary` 键。
