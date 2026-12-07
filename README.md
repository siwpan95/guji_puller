> ⚠️ **2026-12-06 语料已剥离**：本仓现在只是**抓取器**，不再存放语料。
>
> | 原来 | 现在 |
> |---|---|
> | 胡适日记五册（1910–1962，4603 篇 / 237 万字） | → [allin-PKM](https://gitee.com/siwpan98/allin-PKM)（公有领域，公开可读） |
> | kanseki 古籍库 27 MB | → 仓外存档 `../_archive-guji_puller/library`（来源不重分发，**不公开**） |
> | noveldown 小说语料 56 MB | → 仓外存档 `../_archive-guji_puller/output`（有版权，**不公开**） |
>
> 本仓保留：`cli.py`（胡适日记抓取）、`kanseki/pull.py`（按 manifest 选书拉取）、
> `noveldown/` 引擎（已归档）、`selfcheck.py`。语料去哪了、为什么这么分，见
> [allin-PKM 的 DATASHEET](https://gitee.com/siwpan98/allin-PKM/blob/master/DATASHEET.md)。

# guji_puller · 古籍拉取器（原 hushi_twrj 胡适日记）

## 仓库角色定位（投资组合分级 ②）

> 本仓在 siwpan 投资组合（共 133 仓）中定级为 **② 保留**，领域 **爬虫/采集**。
> **角色**：爬虫（归档级）。**2026-12-01 转型**：在胡适日记全档基础上扩展
> 多来源古籍拉取能力（kanseki 子系统），成为「古籍拉取」能力的收敛点。
> 投资组合统一分级索引（多机可查）：[组合分级决策索引 · allin 事实源](https://gitee.com/siwpan/allin/blob/master/docs/事实源/组合分级决策索引.md)。

## 一、胡适日记全档（1910—1962，4603 篇 / 237 万字）

来源：[虚阁网 · 胡适集](https://www.xuges.com/xdmj/hushi/index.htm)（台北商务印书馆版《胡适留学日记》+ 日记抄本）；全编 OCR 卷由《胡适日记全编》影印本识别。
抓取日期：2026-09-08　全部采用 Python 标准库，零第三方依赖。

| 分册 | 年代 | 篇数 | 字数 | 质量 |
|---|---|---|---|---|
| 留学日记（1910—1917） | 十七卷，原名《藏晖室札记》 | 1006 | 448,391 | 结构化文本 |
| **全编 OCR（1919—1949）** | **原书册 3–7，3934 页影印** | **2913** | **1,596,966** | **OCR，未校对** |
| 晚年日记（1950—1953） | 日记 235 篇 | 235 | 62,630 | 结构化文本 |
| **全编 OCR（1954—1962）** | **原书册 8，857 页影印** | **380** | **229,377** | **OCR，未校对** |
| 辑补卷（网络连载） | 1921—1938 片段 | 69 | 31,586 | 网友转抄 |
| **合计** | **1910—1962** | **4603** | **2,368,950** | |

**入口：`阅读器.html`**（双击即用，单文件离线，含全部正文 + 216 张插图 + kanseki 古籍分册）

> 全编 OCR 卷识别率约 95–97%、未经人工校对；辑补卷系 B 站专栏转抄，二手来源。
> 引用前均需核对原件，详见各自 README。

## 二、kanseki · 古籍拉取子系统（2026-12-01 新增）

选书制：只拉 `manifest.json` 清单内书目，不做全量镜像。详见 [kanseki/README.md](kanseki/README.md)。

| 来源 | 通道（实测） | 许可 | 首批书目 |
|---|---|---|---|
| 殆知阁 daizhige-org | GitHub contents/blobs API | 公有领域主张，无明示许可，仅存档不重分发 | 周易 / 论语 / 孟子（简体） |
| Kanripo 漢籍リポジトリ | git clone --depth 1 | **CC BY-SA 4.0** | 史記 130 篇 / 周易（文渊阁本，繁体） |
| 中文维基文库 | MediaWiki API（2026-12-03 复测直连可达并启用；v2 子页逐卷整录） | CC BY-SA 3.0 | 論語（26 子页） |
| **chinese-poetry**（GitHub） | contents/blobs API | **MIT** | 詩經 305 篇 / 論語 / 楚辭 / 古文觀止 225 條 / 唐詩三百首 320 條等 7 书 |
| **文硕阁**（公版书站） | 纯 HTTP：sitemap 全量书目 + reader JSON/HTML 片段接口 | 公版 + 站方开放表述 | 孫子兵法 / 論語 / 世說新語（约 1.4 万本可选书制扩展） |
| **noveldown 引擎**（原 novel-down 并入） | 子进程桥接：虚阁网 / 汉典古籍 | MIT（原作 siwpan） | 紅樓夢（虚阁网 121 章）/ 唐文續拾（汉典 16 卷） |

```bash
python kanseki/pull.py list|pull|verify   # 列书目 / 拉取 / 对账
```

**noveldown 子系统**（`noveldown/`）：原 novel-down 网文爬虫引擎整树并入
（dev-toolkit `archive/novel-down` @20ed66dd，原仓 siwpan/novel-down 退役归档）。
本机实测（2026-12-07）：规则 JSON **312 条**（274 启用；正版 37 / 镜像 272 / 根级 3）。
README 旧值 311/273 已陈旧，**以实测为准**。规则含文库型古籍站
（虚阁网 = 胡适日记同源站、汉典古籍经史子集），
字体反爬解码 / 六层免费拦截 / 断点续爬能力随引擎收入。依赖独立
（`pip install -r noveldown/requirements.txt`），GUI 与打包已裁剪，不影响主线零依赖。

## 三、统一分类与索引（2026-12-07 确认）

全仓统一采用**四维分类**：`内容体裁 × 来源通道 × 权利/准入 × 条目粒度`，口径见
[docs/内容分类体系.md](docs/内容分类体系.md)。**只索引、不入库正文，不做仓外专门存档**；
每条记录带 `mapping`，指向 manifest / 规则文件 / 本地目录 / 源 URL，方便一一查找。

```bash
python index.py build                       # 生成 索引清单.json + 索引清单.md
python crawl/build_index_reader.py          # 生成单文件 索引阅读器.html（零外链）
python selfcheck.py                         # 抓取器 + 索引 + 阅读器自检
python -m unittest discover -s tests -v     # 分类 / 索引 / 题录 / 阅读器单元测试
```

**入口改为 `索引阅读器.html`**（双击即用、按四维筛选、外链直达来源）。旧 `阅读器.html`
依赖已剥离的语料目录，保留为历史构建脚本产物，不再作为当前入口。

本机实测（2026-12-07）：索引共 **897 条 / 启用 847**，其中胡适日记 5、kanseki 21、
noveldown 规则 312、论文 OA 题录 20、作文题录 300、期刊题录 20、报告题录 50，
以及 v2 扩展来源 169（百科/歌词/剧本/arXiv/Crossref/来源登记）。索引记录禁止出现
`body/text/content/fulltext/abstract_inverted_index/essay_text/article_text/journal_text/report_text/lyrics/script_text/entry_text` 键；测试样本可保留，全文一律不入库。

### 论文 OA 题录（P1）

`papers/` 通过 OpenAlex Works API 只拉题录与合法 OA 链接，不下载 PDF、不抓商业库正文：

```bash
python papers/pull.py fetch --limit 20
python papers/pull.py verify
```

题录落位 `PAPER / JSON_API / OA / ARTICLE`；当前样本查询为
`Chinese classics digitization`（2020 年以来 OA），仅作索引样例。

### 作文题录（P1-B）

`essays/` 通过 GitHub contents/blobs API 只拉 AES-Dataset 的 `scores.txt`
（编号 / 标题 / 分数），**不请求任何 `essays/*.txt` 正文**：

```bash
python essays/pull.py fetch
python essays/pull.py verify
```

字节级实测 `scores.txt` 为 UTF-8（此前按终端输出误判 GB18030，已纠正）。
题录落位 `ESSAY / GIT_API / MIT / ARTICLE`，`mapping.essay_url` 一一指向来源作文页；
评分为数据集作者主观标注。许可证 MIT 经 API 实测确认。

### 期刊 / 杂志题录（P2-A）

`magazines/` 走 OpenAlex Sources API，只索引刊级元数据（刊名 / ISSN / 出版方 / 作品数），
不抓文章正文、PDF 或影像：

```bash
python magazines/pull.py fetch --limit 20
python magazines/pull.py verify
```

全国报刊索引本机 urllib 直连实测 HTTP 412，浏览器通道可读但本地不可复现，
留作后续浏览器路线；本链路以 OpenAlex Sources 的可复现 200 响应为准。
题录落位 `MAGAZINE / JSON_API / UNKNOWN / BOOK`（刊级记录，不是单篇）。

### 报告 / 白皮书题录（P2-B）

`reports/` 走 OpenAlex Works 的 `type:report,open_access.is_oa:true`，只索引题录 + OA 链接，
不下载 PDF / 全文：

```bash
python reports/pull.py fetch --limit 50
python reports/pull.py verify
```

百科/工具书原方案本机不可复现（`zh.wikipedia.org` API 超时、`wikidata.org` 连接重置），
故 P2-B 改选报告线。样本查询 `China`，50 条；`type` 字段原样保留以区分报告/工作论文。

### v2 扩展来源（来源覆盖复盘）

根据用户反馈补齐：`REFERENCE` 不只有维基百科，还纳入梗百科 `geng8.com`、萌娘百科公开条目；
百度百科 / gengbaike.cn 本机不可复现，只登记。`PAPER` 不只有 OpenAlex，还纳入 arXiv 与 Crossref；
Semantic Scholar 匿名 429、PubScholar 逐页判断，只登记。`LYRICS` 接 LRCLIB v2 搜索，
`SCRIPT` 接 IMSDb 戏剧目录，`PATENT` 因 USPTO ODP 需 API key 只登记 + 支持用户导出 CSV 导入。
`jdhao.github.io` 类技术教程与用户榜单 10 个论文阅读仓库作为 `TUTORIAL` / `CODE_REPO` 登记。
完整矩阵见 [docs/来源登记.md](docs/来源登记.md)。

```bash
python v2/pull.py fetch        # 百科/歌词/剧本/arXiv/Crossref/来源登记（只元数据）
python v2/pull.py verify
python patents/pull.py verify  # 无 key 时只提示，不失败
```

## 目录结构

```
guji_puller/
├── 索引阅读器.html              ← 当前入口：四维筛选 + 一一映射（只索引，无正文）
├── cli.py                      ← allin 生成 CLI（info/version/index/selfcheck/launch）
├── taxonomy.py                 ← 四维分类口径与来源映射
├── index.py                    ← 索引清单生成器（只元数据，无正文）
├── 索引清单.json / .md          ← 一一对应索引（机器 / 人读）
├── docs/内容分类体系.md         ← 分类口径与数据纪律
├── papers/                     ← 论文 OA 题录（只题录 + OA 链接）
├── essays/                     ← 作文题录（只 scores.txt，无正文）
├── magazines/                  ← 期刊题录（刊级元数据，无正文/PDF/影像）
├── reports/                    ← 报告题录（只 OA 题录，无全文/PDF）
├── v2/                         ← 扩展来源：百科/歌词/剧本/arXiv/Crossref/登记
├── patents/                    ← 专利题录（key-gated + 导出 CSV 导入）
├── docs/来源登记.md             ← 19 条来源矩阵与本机实测状态
├── tests/                      ← 分类 / 索引 / 各题录 / v2 / 阅读器测试
├── selfcheck.py                ← 无头自检（抓取器 + 索引 + 阅读器）
├── crawl/                      ← build_all.py（历史语料构建）+ build_index_reader.py
├── kanseki/                    ← 古籍拉取子系统（manifest 选书制）
│   ├── manifest.json           ← 书目清单
│   ├── pull.py / verify.py     ← 统一 CLI 与对账
│   ├── sources/                ← daizhige / kanripo / wikisource / noveldown 适配器
│   └── library/                ← 本地语料留档，gitignore，不重分发
├── noveldown/                  ← 原 novel-down 引擎（本机实测 312 条规则 JSON）
└── pdf/                        ← 影印本与 OCR 脚本（gitignore）

# 胡适日记分册、全编 OCR、辑补卷及 kanseki/library 已剥离出仓；本仓不再存放语料。
```

## 技术要点

- **零第三方依赖**：urllib / json / git 子进程，兼容原胡适日记管线
- **编码**：老站 GB18030 解码；daizhige / kanripo 均 UTF-8
- **Brotli 坑**：请求头强制 `Accept-Encoding: identity`（200 但乱码的静默失败）
- **网络实测**（2026-12-01）：api.github.com 可达、raw.githubusercontent.com 被阻断
  （daizhige 改走 contents/blobs API）；git https 直连 github.com 可达（kanripo clone）；
  zh.wikisource.org 被阻断（适配器透传标准代理环境变量，manifest 标 `requires_proxy`）
- **礼貌抓取**：串行 + 指数退避 + 明确 UA；Wikimedia 遵守 API 使用指引（≥1s 间隔）
- **卷拆分规则**基于实测形态：daizhige 全角缩进短行（无句读 + 第N/卷N/括注/序号）；
  kanripo org-mode `**`/`***` 篇题与 `N.M《篇名》` 普通行双轨
- **卷号跳号告警**：verify 检测源数据缺标题行（如《孟子》卷三/卷十），内容保留、缺陷显性化

## 复现

```bash
python papers/pull.py fetch --limit 20   # 论文 OA 题录（只题录）
python essays/pull.py fetch              # 作文题录（只 scores.txt）
python magazines/pull.py fetch           # 期刊题录（刊级元数据）
python reports/pull.py fetch             # 报告题录（只 OA 题录）
python v2/pull.py fetch                  # v2 扩展来源（只元数据）
python patents/pull.py verify            # 专利线 key-gated 检查
python index.py build                    # 统一索引清单
python crawl/build_index_reader.py       # 索引阅读器
python selfcheck.py                      # 全量自检
python -m unittest discover -s tests -v
```

历史语料抓取命令（`1910-1917/crawl` 等）随语料剥离不再在本仓复现；抓取器代码保留。

## 阅读器功能（索引阅读器）

- 四维筛选：内容体裁 / 来源通道 / 权利 / 粒度，chip 可多选
- 搜索：标题 / id / 来源 / DOI / OA 链接，实时显示命中数
- 每条记录展示一一映射，可点击直达来源 / OA 链接
- 单文件零外链、窄屏单列、按钮 ≥44px、输入框 ≥16px、适配底部安全区
- **不展示正文**：只展示索引元数据，正文一律不入库

## 说明

本仓只保留抓取器、分类口径与索引；**可拉取内容一律不入库、不做仓外专门存档**，
测试样本可保留。古籍来源许可各异（公有领域主张 / CC BY-SA），随书附「来源许可.md」标注，
重分发前查阅 kanseki/README；论文只索引题录与合法 OA 链接，不下载全文。

## 许可

- MIT-0，见 [LICENSE](LICENSE)。
- MIT No Attribution —— 无署名义务。library/ 内古籍数据的许可以各书「来源许可.md」为准。

## 快速开始

- 本项目为免安装形态：克隆后直接运行（见上方用法）。

<!-- 补写记账：guji_puller（原 hushi_twrj，2026-12-01 转型更名） · 本段由 allin 仓 tools/publish_area_readme_sections.py 依据本仓自身事实补写 -->
