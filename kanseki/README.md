# kanseki · 古籍拉取子系统

> 选书制：只拉 `manifest.json` 清单内书目，不做全量镜像。
> 与胡适日记分册共用同一套归档形态（`index.json + markdown/`），阅读器可复用。

## 来源盘点与借鉴记账（来源 / 许可 / 借用范围 三件齐）

| 来源 | 通道（2026-12-01 实测） | 许可 | 借用范围 |
|---|---|---|---|
| **殆知阁** `daizhige-org/daizhigev20`（data 分支） | GitHub contents/blobs API（raw.githubusercontent 被阻断，api.github.com 可达；全树 sha 缓存 `.cache/daizhige_tree.json`） | 原文公有领域主张；**数据集本体无明示开源许可** | 按书拉取、本地存档，**不重分发** |
| **Kanripo 漢籍リポジトリ** `github.com/kanripo`（一书一仓，KR 号） | git clone --depth 1（git https 直连实测可达） | **CC BY-SA 4.0**（明示） | 按书拉取；重分发需署名 + 同方式共享 |
| **中文维基文库** `zh.wikisource.org` | MediaWiki Action API（extracts 纯文本）；2026-12-01 实测被阻断，**2026-12-03 复测直连 200 可达并启用**；v2 支持目录页子页逐卷整录（論語 26 子页实测） | CC BY-SA 3.0（部分页公有领域） | 单页/子页提取；重分发需署名 + 同方式共享 |
| **chinese-poetry** `github.com/chinese-poetry/chinese-poetry` | GitHub contents/blobs API（与 daizhige 同型，全树 sha 缓存）；**MIT 明示许可**（诗经 305 篇/论语/楚辞/古文观止 225 条/唐诗三百首 320 条等结构化 JSON） | **MIT** | 按书拉取；可自由使用与再分发（保留许可声明） |
| **文硕阁** `www.wenshuoge.com` | **全纯 HTTP 零浏览器**：sitemap-books-1..4.xml 全量书目（约 1.4 万本公版书）→ `/read/{bid}` 页内 `#reader-data` bootstrap → indexUrl 章节目录 → bodyUrl HTML 片段正文（2026-12-03 实测孙子兵法/论语/世说新语）；站方明示「可下载和二次分享」 | 公版书 + 站方开放表述（public-domain-claim） | 按书拉取；重分发前核对其版权页当前表述 |
| **noveldown 引擎**（原 novel-down，dev-toolkit `archive/novel-down` @20ed66dd 并入） | 子进程桥接 `python -m noveldown.cli`；站点规则 161 条，文库型古籍站：**虚阁网**（xuges.com，胡适日记同源站）、**汉典古籍**（经史子集四部） | **MIT**（全哥 siwpan 原作） | 引擎整树收进 `../noveldown/`；依赖独立（requests/bs4/soupsieve），不进 kanseki 零依赖主线 |
| ctext.org CTP API | 未接入。noveldown 规则库有 Cloudflare Turnstile 拦截实测存根（`noveldown/noveldown/rules/genuine/ctext.org.json`）；API 线条款禁止系统性复制/再分发 | 条款受限 | 仅备忘 |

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
│   ├── wikisource.py    extracts API（v2：目录页自动枚举子页逐卷整录），串行 ≥1s、明确 UA（WMF 合规）
│   ├── chinese_poetry.py  chinese-poetry MIT 数据集（三种 JSON 形态拍平：诗体/语录体/嵌套分卷体）
│   ├── wenshuoge.py     文硕阁公版书（bootstrap→index→bodyUrl HTML 片段，串行 0.6s）
│   └── noveldown.py     原引擎桥接（子进程 fetch --formats txt → 章拆条）
└── library/<id>/        落地（进 git）：index.json + markdown/ + 全集.md/.txt + 来源许可.md
```

noveldown 子系统（`../noveldown/`）：原 novel-down 引擎整树（engine/parser/rules/freeguard/
fontdecode 字体反爬/ratelimit 断点续爬等），161 条站点规则中古籍可用线 = 虚阁网（GB2312/UTF-8
分区混合，规则按响应头解码）+ 汉典古籍（`div.article-body`，cid 单调递增即书序）；
ctext.org 为 Turnstile 存根记录了完整实测调研（先秦至清全文库，与 kanseki CTP API 线互补）。

## 已知限制

- daizhige 全树缓存按 sha 取 blob，data 分支更新后删 `.cache/daizhige_tree.json` 重拉即增量刷新
- kanripo 条目粒度为 org-mode `**/**` 篇题，个别仓层级不规整时条目可能偏粗
- wikisource v2 已支持目录页子页整录；后续扩书只需在 manifest 加条目（ref = 页面标题）
- kanripo 繁体 / daizhige 简体为主 —— 机械繁简转换不可靠，原文保留、只标注语言
- **源数据缺陷知情记录**：《孟子》卷三（公孙丑上）/ 卷十（万章下）在 daizhige 源文件
  中无正文标题行（内容完整但归并进相邻卷条目），verify 以告警显性化；待上游修复后重拉即消
