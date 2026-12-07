# papers · 论文 OA 题录索引（P1 试点）

只做**题录 + 合法 OA 链接**索引，**不下载、不入库、不仓外存档全文**。
测试样本可保留；任何全文、摘要倒置索引、PDF 均不写入本仓。

## 来源

- OpenAlex Works API：<https://api.openalex.org/works>
- 许可：API 返回题录元数据按 OpenAlex 服务条款使用；OA 链接指向出版方/仓储自有页面。
- 过滤：`open_access.is_oa:true`，默认附 `from_publication_date`（见 `manifest.json`）。
- 频控：串行单页请求、明确 UA + `mailto`，无并发、无重试风暴。

## 用法

```bash
python papers/pull.py fetch --limit 20
python papers/pull.py verify
python index.py build            # 将论文题录并入全仓统一索引
```

`fetch` 只写 `papers/index.json`（题录字段 + `mapping`），不写正文。
`verify` 检查：id 唯一、OA 链接存在、无 `body/text/content/fulltext` 键。

## 维度落位

`content_type=PAPER`、`channel=JSON_API`、`rights=OA`、`access=PUBLIC_OA_LINK_ONLY`、`granularity=ARTICLE`。

## 明确不做

- 不抓 CNKI / 万方 / 维普正文；不绕机构 IP、登录墙、付费墙。
- 不把 `abstract_inverted_index` 当摘要正文入库；不下载 PDF。
- 不按作者姓名、邮箱等个人信息建索引（仅作者显示名作为题录字段）。
