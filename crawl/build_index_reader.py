#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成单文件索引阅读器（只读索引元数据，零外链，离线可用）。

用法：python crawl/build_index_reader.py [--index 索引清单.json] [--out 索引阅读器.html]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import taxonomy  # noqa: E402

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>guji_puller · 索引阅读器</title>
<style>
:root{--paper:#f7f4ec;--card:#fffdf8;--ink:#27221c;--soft:#665d51;--line:#ded6c7;
--accent:#8c2f26;--accent-soft:#f1e4de;--ok:#1f6f43;--focus:#2d6cdf}
*{box-sizing:border-box}
html,body{margin:0;background:var(--paper);color:var(--ink);font-size:16px;line-height:1.6}
body{font-family:"PingFang SC","Microsoft YaHei",system-ui,sans-serif;
padding:12px 12px calc(20px + env(safe-area-inset-bottom))}
header{max-width:1100px;margin:0 auto 12px}
h1{font-size:21px;margin:0;letter-spacing:1px;color:var(--accent)}
.sub{font-size:13px;color:var(--soft);margin-top:4px}
.stats{font-size:13px;color:var(--soft);margin:8px 0 10px}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}
input[type=search]{flex:1 1 260px;width:100%;min-height:44px;font-size:16px;padding:8px 12px;
border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink)}
input:focus{outline:2px solid var(--focus);outline-offset:1px}
.chip{min-height:44px;padding:7px 13px;border:1px solid var(--line);border-radius:22px;
background:var(--card);color:var(--soft);font-size:14px;cursor:pointer}
.chip:hover{border-color:var(--accent)}
.chip.on{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);font-weight:700}
.list{max-width:1100px;margin:0 auto;display:grid;gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
.card h2{font-size:16px;margin:0 0 6px;line-height:1.5}
.badges{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:7px}
.badge{font-size:12px;padding:2px 8px;border-radius:10px;background:#f0ede4;color:var(--soft)}
.map{font-size:12px;color:var(--soft);word-break:break-all}
.map a{color:var(--accent);text-decoration:none}
.map a:hover{text-decoration:underline}
.empty{text-align:center;color:var(--soft);padding:34px 12px}
.note{max-width:1100px;margin:14px auto 0;font-size:12px;color:var(--soft)}
@media(min-width:760px){body{padding:20px}.list{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
</head>
<body>
<header>
<h1>guji_puller · 索引阅读器</h1>
<div class="sub">只索引 · 无正文 · 每条记录一一对应来源。四维口径：内容体裁 × 来源通道 × 权利/准入 × 条目粒度。</div>
<div class="stats" id="stats"></div>
<div class="bar">
<input id="q" type="search" placeholder="搜索标题 / id / 来源 / DOI / OA 链接" autocomplete="off">
<button class="chip on" data-axis="all">全部</button>
</div>
<div class="bar" id="filters"></div>
</header>
<main class="list" id="list"></main>
<p class="note">本页为离线索引清单，不含正文、全文或章节文本；外部链接由浏览器直接访问来源站。</p>
<script id="INDEX_DATA" type="application/json">__DATA__</script>
<script>
(function(){
  "use strict";
  var payload=JSON.parse(document.getElementById("INDEX_DATA").textContent);
  var records=payload.records||[];
  var axes=[["content_type","体裁"],["channel","通道"],["rights","权利"],["granularity","粒度"]];
  var state={q:"",content_type:new Set(),channel:new Set(),rights:new Set(),granularity:new Set()};
  function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
  function href(mapping){
    var keys=["oa_url","source_ref","demo_url"];
    for(var i=0;i<keys.length;i++){
      var u=mapping&&mapping[keys[i]];
      if(u&&/^https?:\/\//i.test(u))return u;
    }
    return "";
  }
  function mapText(r){
    var m=r.mapping||{},parts=[];
    ["manifest","manifest_id","rule_file","local_dir","reader_id","source_ref","demo_url","doi","oa_url"]
      .forEach(function(k){if(m[k])parts.push(k+"="+m[k]);});
    var u=href(m), text=esc(parts.join("；"));
    return u?'<div class="map"><a href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">'+text+'</a></div>'
            :'<div class="map">'+text+'</div>';
  }
  function buildFilters(){
    var box=document.getElementById("filters");
    axes.forEach(function(ax){
      var counts={};records.forEach(function(r){counts[r[ax[0]]]=(counts[r[ax[0]]]||0)+1;});
      Object.keys(counts).sort().forEach(function(v){
        var b=document.createElement("button");b.className="chip";b.type="button";
        b.dataset.axis=ax[0];b.dataset.value=v;
        b.textContent=ax[1]+" · "+v+" ("+counts[v]+")";
        box.appendChild(b);
      });
    });
  }
  function refreshAll(){
    var q=state.q.trim().toLowerCase();
    var rows=records.filter(function(r){
      var hay=[r.id,r.title,r.source,r.content_type,r.channel,r.rights,r.granularity,
        (r.mapping&&r.mapping.doi)||"",(r.mapping&&r.mapping.oa_url)||""].join(" ").toLowerCase();
      if(q&&hay.indexOf(q)<0)return false;
      for(var i=0;i<axes.length;i++){
        var k=axes[i][0];
        if(state[k].size&&!state[k].has(r[k]))return false;
      }
      return true;
    });
    document.getElementById("stats").textContent=
      "共 "+records.length+" 条 / 启用 "+payload.summary.enabled+" / 当前显示 "+rows.length+" 条";
    var list=document.getElementById("list");
    if(!rows.length){list.innerHTML='<div class="empty">无匹配记录</div>';return;}
    list.innerHTML=rows.map(function(r){
      return '<article class="card"><h2>'+esc(r.title)+'</h2><div class="badges">'+
        '<span class="badge">'+esc(r.id)+'</span><span class="badge">'+esc(r.content_type)+'</span>'+
        '<span class="badge">'+esc(r.channel)+'</span><span class="badge">'+esc(r.rights)+'</span>'+
        '<span class="badge">'+esc(r.granularity)+'</span></div>'+
        '<div class="map">来源：'+esc(r.source)+(r.enabled===false?" · 停用":"")+'</div>'+
        mapText(r)+'</article>';
    }).join("");
  }
  document.getElementById("q").addEventListener("input",function(e){state.q=e.target.value;refreshAll();});
  document.addEventListener("click",function(e){
    var b=e.target.closest("button.chip");if(!b)return;
    if(b.dataset.axis==="all"){
      axes.forEach(function(ax){state[ax[0]].clear();});
      document.querySelectorAll("button.chip").forEach(function(x){x.classList.remove("on");});
      b.classList.add("on");
    }else{
      var k=b.dataset.axis,v=b.dataset.value;
      if(state[k].has(v))state[k].delete(v);else state[k].add(v);
      b.classList.toggle("on",state[k].has(v));
      document.querySelector('button.chip[data-axis="all"]').classList.remove("on");
    }
    refreshAll();
  });
  buildFilters();refreshAll();
})();
</script>
</body>
</html>
"""


def build(index_path: Path) -> dict:
    payload = json.loads(index_path.read_text(encoding="utf-8"))
    ids = [r["id"] for r in payload["records"]]
    if len(ids) != len(set(ids)):
        raise ValueError("索引 id 重复")
    for record in payload["records"]:
        taxonomy.validate_record(record)
        leaked = [k for k in taxonomy.FORBIDDEN_CONTENT_KEYS if k in record]
        if leaked:
            raise ValueError(f"{record['id']}: 索引含正文键 {leaked}")
    return payload


def render(payload: dict) -> str:
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("</", "<\\/")
    return HTML.replace("__DATA__", data)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="build_index_reader", description=__doc__)
    p.add_argument("--index", default=str(ROOT / "索引清单.json"))
    p.add_argument("--out", default=str(ROOT / "索引阅读器.html"))
    a = p.parse_args(argv)
    payload = build(Path(a.index).resolve())
    out = Path(a.out).resolve()
    out.write_text(render(payload), encoding="utf-8")
    print(f"索引阅读器: {payload['summary']['total']} 条 → {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
