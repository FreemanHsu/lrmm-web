# T799 · 有限地图113真实流程驱动（待root执行）

2026-12-09。分派基线2e43fc7及root公共接线工作区，交付时root基线3bf6b57；只拥有本记录与`tests/browser/test_map113_live.py`。未提交、未建worktree，无实服/API/SQL/Chrome/进程/配置/缓存写入。T791/T795原地图、gate、source证据直接复用，不新建解析器或再做全图研究。

## 交付范围

驱动复用`live_owned_session.OwnedSession`正常登录/选角、精确单次POST守卫、快照、截图和正常退出；复用T726/T733的产品`worldPreview.planMove/command`整队移动入口与`moveProgress`。未导入历史资产期望。完整资产投影使用共享`stable_assets`并保留主人完整14项stats、所有宠物完整stats、44与合成技巧，等同近期T784投影范围；当前首次完整入图是前像，112/[41,180]只作历史背景。

root执行路径：正常UI选slot0/arlen1707；仅接受当次112或111。112经已证attr101/x20..24/y174..182进入111；111北attr151/x159..173/y21..25进入113，验证新66落x117..129/y224..229。113从当次落点选最多四个小范围内侧目标之一，实际移动；正常刷新零POST、一次自有resync仅64/69且新66仍113；113南attr151/x117..130/y230..234返回111新66落x160..173/y26..30，完整资产记录并正常logout。未知初始地图在登录选角之后、任何移动之前停止；不使用传送或NPC。

每次计划只在私有Navigation副本中把非目标gate及可见怪物近4格标为不可达，产品导航、模拟和资源不被修改。原flags动态阻挡参与导航；目标门必须metadata与bounds同时匹配。产品生成主人及同行宠物的端点，逐个核验本地参考与最后服务器报告位置的原native路线，分别最多17/49格，且全路径只含普通地面或本次目标gate。不允许宠物跨其它门；其它地图/114/NPC300业务均不在范围。每段最多8步，整次最多80个move、900秒，分段预算24/40/4/12；无失败重发、无碰撞失效自动续走，时间/请求/未知结果均停止后正常退出。

HTTP仅`/api/login`一次、`/api/characters/select`一次、`/api/move`≤80、`/api/resync`一次、`/api/logout`一次；全部精确body经共享one-shot guard。当前经济操作仅允许无操作或confirmed/rejected；pending/conflict/unconfirmed及其它未知状态均停止导航。source摘要额外纳入111/112的world.json与world-data.js、113全部五导出文件及assets-manifest，弥补共享工具默认只覆盖顶层源码的范围。本次write packet只允许64/69/72；移动等待匹配实际request_id/target/generation与原75，切图要求B0或B1计数、新66及69、当前transition记录与原66解析map/cell相等。原捕获没有0x63，本任务不制造或扩捕获此包；B1沿现有计数/transport观察，不输出认证交接材料。

资产保护先比较完整稳定投影；时效与HP/MP单列且原始差异全部保留。时效只能非负下降，HP/MP不得下降且不得超当前上限，其余属性/资产精确相等，任一未知变化停止。跨entry的原67初值/随后BD已知可能存在差异：驱动不会把下降吞掉或自动重新登录直到相等，root按实际快照和原包审查。最终状态仅`observed_map113_roundtrip_requires_asset_review`，不是自动宣称完整资产/存档验收。

## root运行依赖与命令

root先冻结当前源码、正常地图113及旧图provenance接线，核对独占实服租约与实际网关PID、网关offline、已开启现有`var/transition-packets.ndjson`捕获。PID参数仅操作者声明，驱动不通过进程/配置/SQL取得所有权，亦不重启网关。共享工具需要当前Playwright/Chrome，脚本本身只有显式`--execute`才导入启动Chrome。

```sh
.venv/bin/python -B tests/browser/test_map113_live.py --digest
.venv/bin/python -B tests/browser/test_map113_live.py --execute \
  --gateway-pid <root核实的PID> --source-digest <上述冻结摘要> \
  --output var/t799-map113-actual01
```

输出必须不存在；包含report.json、过程截图、仅本轮原捕获增量packets.ndjson及SHA。root需复核每步duration/宠物全stats、原75/66/transition、终态正常close与截图；不得把新图进入等同全部地图实体/战斗/拒绝/Windows验收。失败报告保留，修订脚本或产品后另用新输出，不覆盖旧轮。必要产物在里程碑整理前归档。

## 本次离线检查

Python AST与离线import通过；digest纯计算与gate边界检查通过。Node仅内存合成地面调用现有Navigation/planPartyMove，四项有限检查通过：选定gate可规划、其它gate不进入、错误gate范围拒绝、宠物报告路线穿越禁门拒绝。首轮纯检查断言未通过：测试把错误bounds指向普通地面，暴露门目标枚举缺少metadata精确过滤；已补该过滤。该轮另有测试修改metadata后未更新base64输入，修正了测试输入。没有浏览器/游戏运行，也没有新实服结果。

未验证边界：当前实际113路径/动态实体、跨图整队跟随、实际刷新恢复与完整资产，需要root执行；特殊条件拒绝、114/116分支、NPC300、随机结果、动画/Windows及SQL耐久均未验。本任务在有限驱动交付后停止，不继续派生研究。

## actual01驱动假设修正（2026-12-09）

root执行`var/t799-map113-actual01`：epoch405正常登录，唯一72获得HTTP200及实际主人75、三宠76；随后驱动报`Authoritative party position required`，root正常退出至offline406。该失败原报告/原包不修改，不将其标为113已验，也不重放request80。原因是驱动误把主人专用`position_valid`必备条件应用给每个宠物的后续原生移动反馈，属于验证假设错误。

依据`protocol.decode_update`与`Standalone.authoritative_update`：主人75为slot0，网关明确附加position_valid/resync；宠物76解出slot1..3、cell、target、u32 deadline和低5位budget，当前代数/递增motion_revision由既有slot上下文附加。宠物fresh entry虽有position_valid:true，但后续76替换latest不保证保留该可选标记。修正仅在本driver提取`party_motion`：主人继续严格true；宠物可缺此字段，但显式false、未知非true值或resync仍拒绝；所有参与者slot必须唯一且精确覆盖主人与当次active宠物，宠物代数必须匹配当前storage0槽，原生格子/预算/时钟及接收时间字段完整。每次move的request_id/target/generation匹配和raw75检查继续保持。

有限纯回归已执行：AST/import通过；只读actual01 fresh_assets和failed_current两快照，`current`均通过；11个deepcopy负例全部拒绝（主人缺valid、主人false、宠物false、宠物resync、旧代数、越界格子、缺budget、负deadline、重复slot、缺同行宠、负motion_revision）；原三条76用既有decode_update解析，与failed_current对应原生字段逐项相等。没有修改实服证据、产品或任何其它文件，没有Chrome/API/进程操作。

复查正例及原包的最小离线命令（actual01仅作回归输入，不成为后续实服前像）：

```sh
.venv/bin/python -B - <<'PY'
import json, sys
from pathlib import Path
sys.path[:0] = ['tests/browser', 'gateway']
import test_map113_live as driver
from protocol import decode_update
report = json.loads(Path('var/t799-map113-actual01/report.json').read_text())
states = {r['step']: r['state'] for r in report['steps']
          if r['step'] in ('fresh_assets', 'failed_current')}
for state in states.values(): driver.current(state)
state = states['failed_current']
rows = [json.loads(line) for line in Path('var/t799-map113-actual01/packets.ndjson').read_text().splitlines() if line]
pets = [decode_update(bytes.fromhex(r['data'])) for r in rows
        if r['epoch'] == state['epoch'] and r['data'].startswith('76')]
assert len(pets) == 3
for update in pets:
    motion = next(m for m in state['latest'] if m['slot'] == update['slot'])
    assert all(motion[k] == v for k, v in update.items())
print('Two snapshots and three native pet76 records passed offline')
PY
```

root后续重新冻结摘要、核独占offline并使用新的actual02输出；真实位置仍以新登录为准。本次修正后停止，实服复跑由root执行。

root actual02（20d5827）已实际112→111（407→408），一个普通段+一次gate+111一段，共3次72，HTTP全200；正常offline409。失败current中collision.revision从0→1，NPC25/5:0首次出现，产品trackPartyMove按碰撞引用变化标invalidated，driver过早将其视作结束失败。完整非时效/生命资产相同。root修订仅driver：此具体同epoch碰撞revision增加时只等待，不重发；以产品partyMoveProgress对原actors/generation/target确认整队实际结束，再核同request_id真实反馈；任何未到原目标、换代/其它失败仍停止。新报告记录collision_plan_invalidations。不是把invalidated当reached，不改产品规则。

root actual03有限验收：源507f1e9，410/111→411/113→412恢复113→413/111→414正常offline。16唯一72、20HTTP均200，14普通段+2gate；239源码与346原包根核通过。真实113入127,226，内侧移动到127,220，刷新零POST/同epoch，恢复新66落127,220且只64/69，回111/173,26。两次NPC碰撞revision更新时原计划被UI失效，driver只等待原整队目标与同request反馈，零重发。完整资产除九时效31/33秒递减与入图后的原BD宠物HP/MP回复均相同；恢复前后仅时效，GP4169224835、19背包11装备8宠保持。截图已root目检，无Windows像素/113战斗/NPC300/其它支线/SQL新证声明。gateway54104/parent54086/SSH54103正常结束，五端口空，租约released。见t799-root-verification-03及实际03归档。
