"""Build an offline comparison index in ignored var/. No copying or hosting media."""
import argparse
import csv
from hashlib import file_digest
from html import escape
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT/'docs'
VAR = ROOT/'var'
PAIRS = VAR/'t1801-paired-01'
SCENES = VAR/'t1801-scenes-07'
ITEMS = [
    ('选服', 'login', 'R03', '', '单组本机服务，登录凭据由网关读取。'),
    ('选角', 'selection', 'R05 R48', '', '三个位置分别按角色类型示意。列表不能提供真实发色和穿戴。'),
    ('入图', 'entry', 'R06 R07 R49', 'after-1280x720', '地图不同，比较四角位置与场景覆盖。'),
    ('三宠', 'party', 'R34 R32 R33 C13', 'after-1280x720', '原版演示收回和召出，网页为合成的三宠状态。'),
    ('移动', 'moving', 'R35 C06', 'walking', '网页模拟一段队伍移动。连续改点的实服体验待验。'),
    ('交谈', 'npc', 'R14 C09', 'npc-dialog', '原版守卫远点未移动。网页左窗按原图放大，服务权限和范围独立判定。'),
    ('战斗', 'combat', 'R36 C17 C20', '', '原版有命中。网页对照只到本地请求，目标和队员相同，不代表伤害。'),
    ('施法', 'skill-preview', 'R24 R25', '', '原版格子点头像是其他技能与药品。网页为火球术预览，未见原版同技能实测。'),
    ('背包装备', 'bag', 'R10 R22 R38 R51', 'bag', '新版将全部 80 格放在一起。原版首屏 20 格。'),
    ('宠物口袋', 'pets', 'R09 R50', 'roster', '网页直接展示出战位置和 20 格口袋。'),
    ('角色属性', 'role', 'R11', 'role-drag', '对照等级、经验与属性区。数值来自不同样本。'),
    ('技能列表', 'skills', 'R23', '', '角色和宠物技能沿用各自施法条件。'),
    ('任务', 'quest', 'C05', 'q104', '原版录像含 Q 键和窗口叠放。没有相同任务阶段的实机截图。'),
    ('商店', 'shop', 'R17 R16 R18 R19 R20', '', '原版记录空车取消。此处没有成交证据。'),
    ('仓库', 'warehouse', 'R30 R31', '', '比较左右两栏与切页。打开仓库不证明存取。'),
    ('切图', 'transition', 'R13 R12 C08', '', '原版有到达画面。网页为等待提示，不能据此计算过图耗时。'),
    ('系统退出', 'system', 'R08 R47 R52', '', '网页展示退出入口。实服本轮只在入图等待中退出。'),
    ('合成技巧', 'techniques', 'R40 R41', '', '左右窗口可共存。技能和配方结果需要分别核对。'),
]


def media(path, checksum=None):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Missing local comparison file: '+path.name)
    if checksum:
        with path.open('rb') as stream:
            if file_digest(stream,'sha256').hexdigest()!=checksum:
                raise ValueError('Evidence changed: '+path.name)
    return escape(path.resolve().as_uri(),quote=True)


def picture(url, title):
    if not url:
        return '<p class="missing">未附该场景截图</p>'
    return f'<a href="{url}" target="_blank" rel="noopener"><img src="{url}" alt="{escape(title)}"></a>'


def build(research):
    with (DOCS/'original-client/evidence-index/live.tsv').open() as f:
        records={r['id']:r for r in csv.DictReader(f,delimiter='\t')}
    paired=json.loads((DOCS/'evidence/t1801-experience/paired-scene.json').read_text())
    result=json.loads((SCENES/'report.json').read_text())
    if result['status']!='passed' or not result['source_hashes_stable'] or result['actual_game_server']:
        raise ValueError('Expected stable offline reports')

    def comparison(name):
        return media(PAIRS/name,paired['sha256'][name])

    tabs=[]
    panels=[]
    for title,key,original,old,note in ITEMS:
        tabs.append(f'<a href="#{key}">{title}</a>')
        links=[]
        first=None
        for ident in original.split():
            row=records[ident]
            kind='screenshots' if ident.startswith('R') else 'recordings'
            name=ident+('.png' if kind=='screenshots' else '.mov')
            path=research/kind/name
            url=media(path,row['sha256'])
            if not first and kind=='screenshots':
                first=url
            links.append(f'<a href="{url}" target="_blank" rel="noopener">{ident}　{escape(row["scope"])}</a>')
        previous=media(VAR/'world-loop/ui'/(old+'.png')) if old else None
        fresh=media(SCENES/(key+'.png'),result['screenshots'][key+'.png'])
        if key=='combat':
            previous=comparison('before-1280/attack-request.png')
            fresh=comparison('after-1280/attack-request.png')
        original_view=picture(first,title) if first else '<p class="missing">见下方原版录像</p>'
        panels.append(f"""<section id="{key}"><h2>{title}</h2><p>{note}</p><div class="grid">
        <figure><figcaption>1707 原版实机</figcaption>{original_view}</figure>
        <figure><figcaption>第四阶段 · 离线</figcaption>{picture(previous,title)}</figure>
        <figure><figcaption>第五阶段 · 离线</figcaption>{picture(fresh,title)}</figure>
        </div><details open><summary>原始记录</summary>{''.join(links)}</details></section>""")
    videos=[(comparison(f'{v}-1280/synthetic.webm'),title) for v,title in [('before','第四阶段'),('after','第五阶段')]]
    videos.append((media(SCENES/'synthetic.webm',result['video']['synthetic.webm']),'第五阶段窗口演示'))
    player=''.join(f'<figure><figcaption>{label}</figcaption><video controls preload="none" src="{url}"></video></figure>'
                   for url,label in videos)
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src file:; media-src file:">
<title>猎人 MM · 第五阶段画面对照</title>
<style>
*{box-sizing:border-box}body{background:#101c22;color:#ecf0e7;font:15px/1.65 system-ui;margin:0 auto;padding:2rem 4vw;max-width:2000px}
a{color:#91ddda;text-decoration:none}a:hover,a:focus{color:#ffdb88;text-decoration:underline}
h1,h2{margin:0;color:#ffde96}p{margin:.5em 0 1em;color:#c0cdce}
nav{display:flex;gap:6px;flex-wrap:wrap;padding:.6rem 0;background:#101c22;position:sticky;top:0}
nav a{background:#20363e;color:#fff;padding:4px 11px;border-radius:4px}
section{scroll-margin-top:120px;padding:2rem 0;border-top:1px solid #37515a}
section:target h2{color:#98e8d3}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px}
figure{margin:0}figcaption{color:#eef2ea;margin-bottom:.5em}img,video,.missing{display:block;width:100%;background:#071115;border-radius:6px}
.missing{padding:2rem;text-align:center;color:#9bb0b8}details{margin-top:1rem}details a{display:block}summary{cursor:pointer}
@media(max-width:900px){.grid{grid-template-columns:1fr}nav{position:static}section{scroll-margin-top:0}}
</style><h1>猎人 MM　画面对照</h1>
<p>第五阶段开发中　·　原版沿用既有记录，网页只展示离线测试。角色、地图与数值可能不同。点击画面查看原尺寸。仅限本机。</p>
<nav>"""+''.join(tabs)+"""<a href="#clips">录像</a></nav>"""+''.join(panels)+f"""
<section id="clips"><h2>离线录像</h2><p>前两段用同一近身目标，攻击只到测试替身。第三段串联 18 个页面状态。</p>
<div class="grid">{player}</div></section></html>"""


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--research',type=Path,default=Path.home()/'Documents/lrmm/original-client-research')
    args=parser.parse_args()
    html=build(args.research)
    dest=VAR/'experience'/'comparison.html'
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.is_symlink() or not dest.resolve().is_relative_to(VAR.resolve()):
        raise ValueError('Expected local cache path')
    dest.write_text(html,encoding='utf-8')
    print(dest)
