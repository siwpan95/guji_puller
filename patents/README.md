# patents · 专利题录（key-gated / 导出导入）

专利线已跟进，但**不能伪装成无凭据可抓**：本机核验 PatentsView 旧 API 已迁至 USPTO Open Data Portal，
公开检索 API 需要 ODP API key；Google Patents XHR 本机超时。因此本子系统不预置样本，只提供两条合规路径：

1. 配置 `USPTO_ODP_API_KEY` 后由适配器调用 ODP 检索接口（题录字段，不取全文 PDF）。
2. 用户从 USPTO / Google Patents 自行导出题录文件，用 `--from-file` 转成本仓索引格式。

## 用法

```bash
python patents/pull.py verify                      # 无 index.json 时只提示，不失败
python patents/pull.py from-csv export.csv          # CSV: id,title,assignee,date,url
python patents/pull.py verify
```

`index.json` 若生成，仍只含题录映射，禁止 `body/text/content/claims/description` 键。
专利正文、权利要求书、说明书全文一律不入库。

## 维度落位

`content_type=PATENT`、`channel=KEY_API`（API 路径）或 `MANUAL_EXPORT`（导出文件）、
`rights=KEY_REQUIRED`、`access=KEY_REQUIRED_NO_FETCH`、`granularity=ARTICLE`。
