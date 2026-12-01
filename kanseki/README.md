# kanseki · 古籍拉取子系统

> 选书制：只拉 `manifest.json` 清单内书目，不做全量镜像。
> 与胡适日记分册共用同一套归档形态（`index.json + markdown/`），阅读器可复用。

## 来源盘点与借鉴记账（来源 / 许可 / 借用范围 三件齐）

| 来源 | 通道（2026-12-01 实测） | 许可 | 借用范围 |
|---|---|---|---|
| **殆知阁** `daizhige-org/daizhigev20`（data 分支） | GitHub contents/blobs API（raw.githubusercontent 被阻断，api.github.com 可达；全树 sha 缓存 `.cache/daizhige_tree.json`） | 原文公有领域主张；**数据集本体无明示开源许可** | 按书拉取、本地存档，**不重分发** |
| **Kanripo 漢籍リポジトリ** `github.com/kanripo`（一书一仓，KR 号） | git clone --depth 1（git https 直连实测可达） | **CC BY-SA 4.0**（明示） | 按书拉取；重分发需署名 + 同方式共享 |
| **中文维基文库** `zh.wikisource.org` | MediaWiki Action API（extracts 纯文本）；**实测被网络阻断**，需标准代理环境变量（`HTTPS_PROXY`），manifest 标 `requires_proxy` 默认禁用 | CC BY-SA 3.0（部分页公有领域） | 单页提取；重分发需署名 + 同方式共享 |
| ctext.org CTP API | 未接入。条款禁止系统性复制/再分发，仅适合检索引用级集成 | 条款受限 | 本期不做，仅备忘 |

明确不做：书格 / 国图中华古籍资源库（影印影像无全文，与仓内 OCR 管线重复）、
古诗文网（无 API、防爬严）、国学大师（与殆知阁同文本源且非首选版本）。

## 用法

```bash
python kanseki/pull.py list            # 列书目（含已拉/禁用状态）
python kanseki/pull.py pull --all      # 拉全部 enabled 书目
python kanseki/pull.py pull shiji-kr   # 拉单本
python kanseki/pull.py verify          # library 对账
```

GitHub API 带令牌限速 5000/h（匿名 60/h）：自动按序取 `GITHUB_TOKEN` 环境变量 → `git credential fill`（github.com）→ 匿名。

## 目录结构

```
kanseki/
├── manifest.json        选书清单（id / 来源 / 定位符 / 许可 / 语言）
├── pull.py              统一 CLI：list / show / pull / verify
├── verify.py            library 对账（计数 / 编码 / 孤儿文件 / 许可标注）
├── sources/
│   ├── daizhige.py      contents/blobs API + 全树 sha 缓存 + frontmatter/缩进卷拆分
│   ├── kanripo.py       git clone + org-mode(mandoku) 解析（*** 篇题为条目）
│   └── wikisource.py    extracts API，串行 ≥1s、明确 UA（WMF 合规）
└── library/<id>/        落地（进 git）：index.json + markdown/ + 全集.md/.txt + 来源许可.md
```

## 已知限制

- daizhige 全树缓存按 sha 取 blob，data 分支更新后删 `.cache/daizhige_tree.json` 重拉即增量刷新
- kanripo 条目粒度为 org-mode `**/**` 篇题，个别仓层级不规整时条目可能偏粗
- wikisource v1 仅单页整录，分卷页（如論語各卷子页）为 v2 扩展
- kanripo 繁体 / daizhige 简体为主 —— 机械繁简转换不可靠，原文保留、只标注语言
- **源数据缺陷知情记录**：《孟子》卷三（公孙丑上）/ 卷十（万章下）在 daizhige 源文件
  中无正文标题行（内容完整但归并进相邻卷条目），verify 以告警显性化；待上游修复后重拉即消
