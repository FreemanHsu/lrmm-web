# T676 · 新生269正常召唤、联合移动、收回与恢复

有限离线交付三个新文件，root独占实服、浏览器、API、SQL、进程、配置及共享缓存。SHA绑定T670 actual01 report、root proof与原始包；完整311/312六宠、背包、金币及44基线重放，旧307失败/冲突保持原样。不沿用旧坐标作为当前坐标。

正常登录slot2、宠物面板口袋0→active0，取消未提交预览零POST后唯一8D。仅实际7B8F及随后完整BC、当前请求confirmed、原包/owner连续revision序列一起确认。新269 HP0普通态可召唤，不注入HP、不发复活。最多60秒只读等真实BD；有实际正HP才最多两段短普通057联合canvas移动，真实75/76逐代确认。未回HP如实partial，正常收回恢复。未知不重发，仅关闭已证归属连接。

唯一8C，实际53→8E→完整新67回首空0；一次production resync核全六宠/背包/GP/44技巧，仅实际目标owner原包证明的属性及既有时效差异允许。正常logout。无C3/9F/A0、NPC服务open/query、战斗、拾取、物品或SQL。正常选择/取消与旧流/旧意图隔离同时核验。原269/NPC18/19资源由root另行添加，截图不声称未检查的绘制细节。

`--help`、`--print-source-digest`与单测全离线；`--preflight-only`不打开浏览器。真实入口 `--execute-generated-pet-cycle-live --exclusive-root-lease`，沿T670全部source/loaded commit/digest、fresh offline/PID/root lease和原包prefix参数；before_epoch≥313，purpose须含T676，historical_evidence_sha256绑定本驱动PINS。总时间30..600秒。输出全新var/t676-*，不创建或截断root原捕获。

尚未执行真实召唤、BD、移动或恢复，不声称SQL或崩溃耐久。每里程碑验收集成后root核停用、补丁等价/实际集成及无独有var成果，归档证据后清理任务树/临时本地分支；保留活跃、未验收、用户、main与主集成，不推送、不改历史。

离线专项最终18项通过（1.779秒），命令 `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p test_generated_pet_cycle_live_driver.py -v`。Python socket在每项禁用；历史完整67/raw/SSE读实际证据，其余构造控制包/移动原文及mock明确synthetic。覆盖T670三SHA/六宠资产、7B8F零HP+完整BC、缺证/旧epoch/序列revision空洞/非目标及44漂移、53/8E/new67首空0、两次移动及单操作预算/毒化后只关闭、正常UI取消、60秒无HP partial、mock resync旧收据隔离、当前66位置、原native双路径、75/76原文SSE配对和归属变化禁止关闭。`--help`、`--print-source-digest`也离线通过；未重复默认全量回归。

root原始journal必须包含66/六67/68/43/44与53/8E/8F/BC/BD、75/**76**；驱动追加边界读取，按每个事件实际received_ms/opcode与严格顺序绑定原文后重演生命周期，不接受只有数字摘要。每次save均归档当前原包，包括失败路径；原始root journal始终保留。实际pet76没有主角75的position_valid字段，以motion_revision>0、同generation/request/target、实际76各字段证明，不制造字段。实际HP回复只标记有原始BD00/index10且正HP的观察，不把MP增量当HP回复；BC若已正HP可正常移动，BD是否观察单独记载。

本任务没有独有var产物、没有运行实服或修改生产/共享缓存；交付提交后停止写入。原269及NPC18/19可见截图由真实root运行产生，未接未知绘制诊断接口。

## root actual01：部分实服证据，收回未派发

冻结ef1dc27，入图314。根核707源/108静态/7图/22原包；8D/8F/BC成功，实际BD到HP3/MP3，两段75/76确认。收回HTTP409来源变化（预览HP2→当前3），零8C/53/8E，未重试；原failed报告保留。正常offline315/retry0/closed314，55017已停。全部非目标资产与44不变。下步新任务只从active269收回/恢复，不重复召唤移动。

root复核命令最初把静态相对路径误作根目录、后将active投影误喂仅完整67的cross_entry比较器，均在检查阶段停止；已修为web相对路径、先跨入图比完整六口袋，再本epoch原包重演+非宠资产比较，所有实际检查通过。图中NPC18/19临时标记另列缺口，不升级T674资源验收为实服绘制成功。

可复验实际包与状态（完全离线；源/静态707/108指纹是在停止网关前按原ef1dc27实测树核对，以下不把当前树冒充旧树）：

```sh
.venv/bin/python - <<'PYCODE'
import sys
from pathlib import Path
from copy import deepcopy
sys.path.insert(0, 'tests/browser')
import test_generated_pet_cycle_live as d
out = Path('docs/evidence/t676-generated-pet-actual01')
r = d.read(out/'report.json')
raw = d.raw_rows((out/'transition-packets.ndjson').read_bytes())
last = r['steps'][-1]['state']
entry = next(x['state'] for x in r['steps'] if x['step'] == 'entry_314')
assert d.sha(out/'transition-packets.ndjson') == r['raw_sha256']
for shot in r['screenshots']:
    assert d.sha(out/shot['file']) == shot['sha256']
d.prior.assets(d.baseline()['world'], entry, cross_entry=True)
d.replay(last, r['events'], raw)
z = r['summon']
d.operation_result(z['before'], z['after'], z['body'], r['events'], raw, d.SUMMON)
for w in r['walks']:
    d.movement_evidence(w['before'], w['after'], w['plan'], w['response'], r['events'], raw)
expected = deepcopy(entry['world'])
expected['pets'] = deepcopy(last['world']['pets'])
d.prior.assets(expected, last)
assert d.core.techniques(last) == d.h.TECHNIQUES
assert last['packet_counts'].get('zone:send:140', 0) == 0
assert not any(int(x['data'][:2], 16) in (0x53, 0x8e) for x in raw)
assert next(x for x in r['responses'] if x['path'] == d.RECALL)['status'] == 409
d.offline(r['terminal_state'], 315, attempt=314, zones=1, retry=0)
print('Actual summon, two joint moves, no recall dispatch, normal close verified')
PYCODE
```
