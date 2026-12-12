"""Build a single local, offline page from the audited tables. No server needed."""
import argparse
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path, help='destination .html outside Git')
path = parser.parse_args().output.resolve()
if path.suffix != '.html' or path.is_relative_to(root.parents[1]):
    parser.error('use an .html file outside the checkout')


def read(p):
    with p.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


records = [row for p in sorted((root/'systems').glob('*.tsv')) for row in read(p)]
web = read(root/'resources/crosswalk.tsv')
sources = [row for p in sorted((root/'evidence-index').glob('*.tsv')) if p.stem in ('history','live')
           for row in read(p)]
payload = json.dumps([records, web, sources], ensure_ascii=False).replace('<', r'\u003c')
page = """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>猎人 MM 1707 · 原版功能检索</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f5ef;color:#152e36;font:15px/1.65 system-ui,sans-serif}
header{background:#10353a;color:#fff;border-top:5px solid #f4ba60}header>div,main{max-width:1260px;margin:auto;padding:22px 4%}
h1,h2,h3,p{margin:0 0 9px}h1{font-size:25px}small,code{font:13px/1.6 ui-monospace,monospace}
header small{color:#efca8b}header p{color:#d4e8e4}nav{display:flex;gap:10px;flex-wrap:wrap}
input,select,button{font:inherit;color:inherit;border:1px solid #c7d3ce;background:white;border-radius:6px;padding:8px 12px;min-width:0}
input{flex:1 1 245px}button{cursor:pointer}button:hover,button[aria-current=true]{background:#e1eee7;border-color:#1b7467}
section{display:grid;grid-template-columns:minmax(250px,31%) 1fr;gap:20px}
#list{display:flex;flex-direction:column;gap:6px;max-height:68vh;overflow:auto;padding:2px 5px 5px 1px}
#list button{text-align:left;display:flex;gap:10px;align-items:baseline}#list span{flex:1}code,b,h3{color:#136359}h3{font-size:15px;margin:0}
#stats{margin:12px 0;color:#506660}article{background:white;border-radius:10px;padding:20px 24px;overflow-wrap:anywhere;box-shadow:0 2px 12px #2131250d}
h2{font-size:22px}article div{border-top:1px solid #e0e8e1;padding-top:12px;margin-top:12px}
article img{width:100%;height:auto;display:block}article a{color:#136359}article small{color:#5d6d6b}article p{white-space:pre-wrap}summary{cursor:pointer;color:#166459}
@media(max-width:750px){section{display:block}#list{max-height:26vh;margin-bottom:16px}article{padding:16px}select{flex:1}header>div,main{padding:14px}h1{font-size:21px}}
</style>
<header><div><small>1707　/　原客户端研究　　 MAIN 4de48598　·　2026-12-12</small>
<h1>猎人 MM　功能与体验对照</h1><p>按玩家动作、原版编号或 WEB 编号检索。关联只表明对照范围，实机结论以具体证据为准。</p></div></header>
<main><nav><input id="search" aria-label="检索" placeholder="如 召回、W14、WEB:E10-P、S05">
<select id="system" aria-label="系统"><option value="">全部系统</option><option value="L">登录与会话</option><option value="W">世界与任务</option><option value="I">界面与社交</option><option value="B">战斗与宠物</option><option value="K">背包与经济</option><option value="V">视觉与声音</option></select>
<select id="priority" aria-label="优先级"><option value="">全部优先级</option><option>P0</option><option>P1</option><option>P2</option><option>P3</option></select>
<select id="evidence" aria-label="原版来源"><option value="">全部来源</option><option value="E1">E1 本轮实机</option><option value="E2">E2 历史实机</option><option value="E3">E3 静态确认</option><option value="E4">E4 候选</option><option value="E5">E5 网页或服务端旁证</option></select>
<button id="reset">清除</button></nav><p id="stats" role="status"></p>
<section><div id="list"></div><article id="detail"></article></section>
<details><summary>未直接映射的网页项目</summary><div id="unmapped"></div></details></main>
<script>
const [features,web,historyRows]=DATA_HERE;
const el=id=>document.getElementById(id),controls=['search','system','priority','evidence'].map(el);
const add=(parent,tag,txt='')=>{const n=document.createElement(tag);n.textContent=txt;parent.append(n);return n};
const list=el('list'),detail=el('detail');
for(const r of features){
 r.matrix=web.filter(w=>w.research.split(',').includes(r.id));
 r.sources=historyRows.filter(w=>w.features.split(' ').includes(r.id));
 r.levels=new Set([...(r.source.match(/E[1-5](?![0-9])/g)||[]),...r.sources.map(x=>x.grade)]);
 r.words=Object.values(r).filter(x=>typeof x==='string').concat(r.matrix.map(w=>w.feature),r.sources.map(s=>s.id+" "+s.scope)).join(' ').toLowerCase();
}
function focusRow(r,button){
 for(const c of list.children)c.setAttribute('aria-current',String(c===button));
 detail.replaceChildren();
 add(detail,'code','OC:'+r.id+'　·　'+r.priority+'　·　'+[...r.levels].sort().join(' / '));add(detail,'h2',r.name);
 for(const [label,value] of [['玩家入口',r.entry],['操作与反馈',r.behavior],['例外与未明条件',r.exceptions],['原版依据与旁证',r.source],['网页 main',r.web],['差异',r.gap],['怎么验收',r.check]]){add(detail,'h3',label);add(detail,'p',value)}
 for(const s of r.sources){let box=add(detail,'div');add(box,'b',s.id+'　'+s.grade+'　'+s.scope);add(box,'p',s.path);
 if(s.grade==='E1'&&/^original-client-research[/](screenshots|recordings|audio)[/][RAC][0-9]+[.](png|mov|wav)$/.test(s.path)){
 const link=add(box,'a','查看原件　'+s.mtime_SH);link.href=s.path.slice(s.path.indexOf('/')+1);link.target='_blank';link.rel='noopener';
 if(s.path.endsWith('.png')){const im=add(link,'img');im.loading='lazy';im.alt=s.scope;im.src=link.href}
 add(box,'p','SHA-256　'+s.sha256)}}
 for(const w of r.matrix){let box=add(detail,'div');add(box,'b','WEB:'+w.web+'　'+w.feature+'　·　'+w.main_status);add(box,'p',w.gap);add(box,'small',w.main_source+'　·　维度 '+w.dimensions);
 if(w.stage4_549f2eea!=='-')add(box,'p','第四阶段 549f2eea　'+w.stage4_549f2eea)}
}
function render(){
 const [q,system,p,e]=controls.map(n=>n.value.trim()),term=q.toLowerCase();
 const result=features.filter(r=>r.id.startsWith(system)&&(!p||r.priority===p)&&(!e||r.levels.has(e))&&
 (term.startsWith('web:')?r.matrix.some(w=>w.web.toLowerCase()===term.slice(4)):/^(oc:)?[bikwlv][0-9]+$/.test(term)?r.id.toLowerCase()===term.replace('oc:',''):r.words.includes(term)));
 el('stats').textContent=result.length+' / '+features.length+' 条核对项　·　网页矩阵 '+web.length+' 行　·　来源可重叠，优先级含风险复核';
 list.replaceChildren();detail.replaceChildren();
 for(const r of result){const btn=add(list,'button');add(btn,'code',r.id);add(btn,'span',r.name);add(btn,'small',r.priority);btn.onclick=()=>focusRow(r,btn)}
 if(result.length)focusRow(result[0],list.firstChild);else add(detail,'p','当前筛选下没有记录。未直接映射的 WEB 项见下方。');
 list.scrollTop=0;
}
for(const w of web.filter(w=>w.research==='-'))add(el('unmapped'),'p',w.web+'　'+w.feature+'　'+w.gap);
controls.forEach(n=>n.oninput=render);el('reset').onclick=()=>{controls.forEach(n=>n.value='');render()};render();
</script></html>""".replace('DATA_HERE', payload)
path.write_text(page, encoding='utf-8')
print(path, len(records), len(web))
