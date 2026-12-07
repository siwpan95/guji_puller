# essays · 作文题录索引（P1-B 试点）

只索引 **AES-Dataset** 的 `scores.txt`（编号 / 标题 / 分数），**不下载、不入库作文正文**。
`essays/A-0001..A-0300.txt` 只在来源仓库保留，本子系统用 `mapping.essay_file` 一一指向。

## 来源与许可

- 仓库：<https://github.com/declan-haojin/AES-Dataset>
- 默认分支：`master`；许可：**MIT**（API 实测 `license.spdx_id=MIT`）
- 通道：GitHub contents/blobs API（raw.githubusercontent 实测被阻断，不用 raw）
- 编码：字节级实测 `scores.txt` 为 **UTF-8**（曾按终端输出误判 GB18030，已纠正），按 tab 分列：`essay_id \t title \t score`
- 数据规模：本机实测 300 行，对应 300 篇作文

## 用法

```bash
python essays/pull.py fetch
python essays/pull.py verify
python index.py build
```

## 维度落位

`content_type=ESSAY`、`channel=GIT_API`、`rights=MIT`、`access=PUBLIC_REDISTRIBUTABLE`、`granularity=ARTICLE`。

## 数据纪律

- 只取 `scores.txt` 的题录字段；**不请求任何 `essays/*.txt` 正文 blob**。
- 索引记录禁止 `body/text/content/fulltext/essay_text` 键。
- 本仓 `essays/` 只允许 README / manifest / pull.py / index.json；测试样本可保留。
- 评分是数据集作者主观标注，索引里以 `score` 原样保留并注明来源。
