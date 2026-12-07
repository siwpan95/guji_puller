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
**311 条站点规则**（273 启用，覆盖 570+ 域名；2026-12-03 镜像池大扩容）含文库型古籍站
（虚阁网 = 胡适日记同源站、汉典古籍经史子集），
字体反爬解码 / 六层免费拦截 / 断点续爬能力随引擎收入。依赖独立
（`pip install -r noveldown/requirements.txt`），GUI 与打包已裁剪，不影响主线零依赖。

## 三、统一分类与索引（2026-12-07 确认）

全仓统一采用**四维分类**：`内容体裁 × 来源通道 × 权利/准入 × 条目粒度`，口径见
[docs/内容分类体系.md](docs/内容分类体系.md)。**只索引、不入库正文，不做仓外专门存档**；
每条记录带 `mapping`，指向 manifest / 规则文件 / 本地目录 / 源 URL，方便一一查找。

```bash
python index.py build                       # 生成 索引清单.json + 索引清单.md
python -m unittest discover -s tests -v     # 分类与索引机械自检
```

本机实测（2026-12-07）：索引共 **358 条 / 启用 320**，其中胡适日记 5、
kanseki 21、noveldown 规则 312、论文 OA 题录 20。索引记录禁止出现
`body/text/content/fulltext/abstract_inverted_index` 键；测试样本可保留，全文一律不入库。

### 论文 OA 题录（P1）

`papers/` 通过 OpenAlex Works API 只拉题录与合法 OA 链接，不下载 PDF、不抓商业库正文：

```bash
python papers/pull.py fetch --limit 20
python papers/pull.py verify
```

题录落位 `PAPER / JSON_API / OA / ARTICLE`；当前样本查询为
`Chinese classics digitization`（2020 年以来 OA），仅作索引样例。

## 目录结构

```
guji_puller/
├── 阅读器.html                 ← 总集阅读器（4898 篇 = 胡适日记 + kanseki 古籍）
├── cli.py                      ← allin 生成 CLI（info/version/selfcheck/launch）
├── taxonomy.py                 ← 四维分类口径与来源映射
├── index.py                    ← 索引清单生成器（只元数据，无正文）
├── 索引清单.json / .md          ← 一一对应索引（机器 / 人读）
├── docs/内容分类体系.md         ← 分类口径与数据纪律
├── papers/                     ← 论文 OA 题录（只题录 + OA 链接）
├── tests/                      ← 分类、索引、论文题录单元测试
├── selfcheck.py                ← 无头自检（抓取器 + 索引一致性）
├── 1910-1917/ 1950-1953/       ← 胡适日记结构化分册
├── 全编OCR-1919-1949/ 全编OCR-1954-1962/   ← 全编 OCR 卷
├── 辑补-网络连载/               ← 辑补卷（B 站 412 指纹风控踩坑记录见其 README）
├── crawl/                      ← 总集构建 + 端到端校验
├── kanseki/                    ← 古籍拉取子系统（manifest 选书制）
│   ├── manifest.json           ← 书目清单
│   ├── pull.py / verify.py     ← 统一 CLI 与对账
│   ├── sources/                ← daizhige / kanripo / wikisource / noveldown 适配器
│   └── library/                ← 落地（一书一目录，进 git）
├── noveldown/                  ← 原 novel-down 引擎（规则驱动拉取，161 站点规则）
└── pdf/                        ← 影印本与 OCR 脚本（gitignore）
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
cd 1910-1917/crawl && python fetch.py --all && python parse.py && python dl_images.py && python gen_txt.py
cd ../../1950-1953/crawl && python fetch.py && python verify.py --dl-img && python parse.py
cd ../../辑补-网络连载/crawl && python fetch_bili_browser.py && python dl_images.py && python parse_bili.py
python kanseki/pull.py pull --all && python kanseki/pull.py verify
cd crawl && python build_all.py && python verify_all.py
python selfcheck.py
```

## 阅读器功能

- 侧边栏：分册 → 卷/年份 → 条目，三级可折叠；kanseki 古籍按「篇目」分组
- 全文搜索（标题 + 正文），命中高亮，实时显示匹配数
- `←` `→` 翻上一篇/下一篇；`A-` `A+` 调字号；窄屏抽屉式目录
- 通过 `#id` 锚点记忆当前篇目

## 说明

内容为第三方站点/开源数据集已公开的文献资料，仅作个人学习研究用的本地存档。
古籍来源许可各异（公有领域主张 / CC BY-SA），随书附「来源许可.md」标注，重分发前查阅 kanseki/README。

## 许可

- MIT-0，见 [LICENSE](LICENSE)。
- MIT No Attribution —— 无署名义务。library/ 内古籍数据的许可以各书「来源许可.md」为准。

## 快速开始

- 本项目为免安装形态：克隆后直接运行（见上方用法）。

<!-- 补写记账：guji_puller（原 hushi_twrj，2026-12-01 转型更名） · 本段由 allin 仓 tools/publish_area_readme_sections.py 依据本仓自身事实补写 -->
