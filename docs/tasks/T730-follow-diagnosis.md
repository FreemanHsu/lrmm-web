# T730 · 多宠跟随有限只读定位

2026-12-08；任务基线 `336d30b`。只读取主库代码、当前碰撞投影和归档 actual01，执行无文件输出的 Node/Python 离线核算；唯一写入本报告。没有网络/API/SQL/Chrome、进程管理、实服操作、缓存生成或产品修改，没有独有 var。root 同时推进实服期间 HEAD 已变化；本分析使用的 `web/navigation.js`、`web/world-player.js` 与 336d30b 无差异，driver 关键 PLAN 另以 `git show 336d30b:tests/browser/test_fireball_live.py` 核对。已读 CURRENT、CONTRACTS 移动/区域约定、T728 与 T729（含原 Stop 三宠距离门禁补充）。

## 结论

**明确原因已收束：主人可达不等于队形中每只宠物可达。第 5 次普通网页移动把后两宠直接指向障碍另一侧；原 native 严格降分选路准确重现两宠停在 175,126。之后的无 route/action 只是停步，不是跟随完成。** 不是出口坐标坏格、不同碰撞通道误用或新增召唤/资产问题；无须重做完整寻路研究。

网页 `world-player.js:317–323` 只为主人求路线，取主人终点前三个前驱作为各真实宠槽目标，没有逐宠验证其当前起点到该目标的 native 可达性。`owner_move_plan.py` 只核参与槽/代际并编码，不承诺可达或到达，符合现有契约，不能用其通过替代路线验证。

`navigation.js:47–55` 的 nativeStep 只接受严格降分邻格，不会为绕障先远离目标。`Simulation.plan` 接受 stalled 部分路径；`move` 在路径耗尽后将 action 归零。真实服务器又回报 cell==target==175,126，页面正确接收停止结果。`live-connection.js:198` 收 motion 即清 pending，这是收到回复，不能表示到达原请求目标。driver PLAN/walk 仅检查 pending 为空且全部 action/route 为空，随后继续只给主人选择最多 8 格的候选，所以会让主人继续走到出口、后两宠持续停在原地。

本次离线 Simulation **实际上正确画出落后**，并没有把两宠模拟到主人身旁；被误判的是验证器“空闲即完成”的条件。无需为了修验证器而改写权威位置或模拟结果。

## 实际证据与离线重现

来源：`docs/evidence/t728-fireball-actual01/report.json` 的 requests / normal_move_111_4、5 和后续 latest；碰撞直接使用快照 `world.map_collision.flags_b64`（active/map111/revision3），不生成或修改地图。

| actor | 第 5 段起点参考 | 实际请求目标 | native 结果 |
|---|---|---|---|
| 主人 0 | 176,128 | 184,124 | ok，到目标 |
| 宠 0 / actor1 | 175,128 | 183,125 | ok，到目标 |
| 宠 1 / actor2 / 2035 | 174,128 | 182,125 | 174,128 → 175,127 → **175,126，stalled** |
| 宠 2 / actor3 / 2034 | 173,128 | 181,126 | 173,128 → 174,127 → **175,126，stalled** |

前段终点只是离线重现起点参考，不泛化为任意时刻的权威精确坐标；本次第5段回包及后续停止位置相符。channel0（mask1）和宠物 channel1（mask2）在这四条路径的结果完全一致。175,126 本身 flag0，右邻 176,126/176,127 为 flag7；有路但必须先向下绕回 175,127/175,128。A* 可以发现这条绕行路线，native 不允许先增加分数，因此直指更远目标不会自行脱困。

后续实际 76 明确重复“接受新远目标 → 原地停止”，例：

```text
2167403689.305625 7625af7ebd78fee0be13 actor2 175,126 → 189,120
2167403691.135541 7625af7eaf7e07e1be13 actor2 175,126 → 175,126
2167408010.135958 7625af7ecf78e8f1be13 actor2 175,126 → 207,120
2167408012.233458 7625af7eaf7ee8f1be13 actor2 175,126 → 175,126
2167408011.038166 7645af7ece78e8f1be13 actor3 175,126 → 206,120
2167408013.201125 7645af7eaf7ee8f1be13 actor3 175,126 → 175,126
```

结合 T729 已定位原 `XHERO::Stop` 三宠距主人≤5才继续 ClientMoveZone，这两宠落后足以解释实际出口受阻；不是延长等待便能解决的跟随问题。此处复用 T729 原证，没有新增原服行为假设。

## 最小产品修补建议（本轮未实现）

1. 在正常有界步行规划中复用一个纯 `party move plan` helper：沿现有主人路线从远到近选候选，为同次 72 的每个实际参与宠槽计算原队形目标，并从该 actor 的当前运动参考检验其 **native/channel1 完整可达**。任一 stalled 就缩短主人候选，不能仅检查主人 status。保留真实 serverSlot/generation、variant1 省略规则、当前 epoch/碰撞版本。它只选择下一段意图，不把 A* 全路径或本地坐标写入权威状态。
2. 普通 command、自动步行及其测试 preview 使用同一份计划结果，避免 driver 复制另一套目标计算。对普通直接点击若不能安全拆段，至少明确反馈哪只宠物受阻并不继续整队自动推进；若实现分段继续，必须有界、可取消，遇换代/碰撞变化/停止回包与预期不符就重规划或停止，不能盲目循环补发相同远目标。是否保留原直接点击的 stalled 语义需由 root 确认产品入口设计；本报告不声称原客户端本就保证所有长点选自动绕障。
3. 对“停步”“到达请求目标”“满足出口整队条件”分开判定。保留每次实际计划目标及成员代际，遇 76 原地停止但不同于请求目标，报告 stalled 并停止本段推进。纯模拟 cell==原请求目标只是本地到位参考；真实出口成功仍只认新地图/新 epoch/完整快照，不用估时或 pending 清空冒充。特别不能只把检查改为 cell==最新 target：停止回包会把 target 改回 175,126。
4. 不更改 native 贪心规则、不取消地图障碍、不传送宠物、不通过自动收回/重登规避门禁。导航 channel 参数可作为该共享 helper 的小型配套，避免用角色 mask 推断宠物；本案例两通道一致，单独改 channel **不会**解决故障。

本次固定现场的最小有效拆段已离线证明：先主人 **181,126**，宠物目标依次 **180,127 / 179,127 / 178,128**；四 actor 全部 native ok。再按普通 command 到 **184,124**，四 actor 仍全部 ok。原 8 格候选失败，向前缀缩短时 7、6 格仍有宠 stalled，5 格首次整队可达。无需全图搜索，也无需已落后状态下不断重发原目标。此拆段仅为可复现离线修补证据，不是已实服验收。

## 必要验证范围

- 固定 actual01 碰撞与第4段位置，旧第5段必须复现两宠到175,126且 driverIdle=true，同时到原请求目标=false；不能把原 failed 改写成功。
- 新共享计划选择整队可达的第5格候选，接下一段到原184,124后四 actor 都到各自计划目标；验证实际 command 使用与 preview 完全相同的 body。
- 用上述真实76序列验证 pending 已清仍能识别原请求目标未到，停止同一路线的无效自动推进；新 epoch/宠槽换代/取消/碰撞变化丢弃旧计划。稀疏宠槽沿现有契约复用已有测试，仅新增该 helper 的关联断言。
- root 后续有合适真实移动场景时做一次正常绕障→整队反馈→普通出口新完整快照的有限验收；本报告不授权、不发起操作，不重复经济或合成测试，不以脚本到点替代转区证据。

## 无写入复现脚本

在仓库根目录运行以下 Node stdin 脚本。只读取已有证据与生产纯模块，无网络/文件写入。若后续产品已修复，旧行为复现需在336d30b只读版本中执行；原数据不得修改。

```sh
node <<'JS'
const fs=require('fs'),assert=require('assert/strict');
const N=require('./web/navigation.js');
const r=JSON.parse(fs.readFileSync('docs/evidence/t728-fireball-actual01/report.json'));
const s=r.steps.find(x=>x.step==='normal_move_111_4').state;
const c=s.world.map_collision;
const nav=new N.Navigation(c.width,c.height,Buffer.from(c.flags_b64,'base64'));
const starts=s.latest.map(a=>({x:a.target[0],y:a.target[1]}));
const history=[{x:175,y:128},{x:174,y:128},{x:173,y:128}];
function create(){
 const sim=new N.Simulation(nav,starts[0],starts[1]);
 sim.player.history=history.map(x=>({...x}));
 sim.pets.forEach((a,i)=>{
  a.cell={...starts[i+1]};a.pos=N.gridToWorld(a.cell.x,a.cell.y);a.target={...a.cell};
 });return sim;
}
function finish(sim,goal){sim.command(goal);for(let i=0;i<2000;i++)sim.tick(25);}
const old=create();finish(old,{x:184,y:124});
assert.deepEqual(old.pets.slice(1).map(a=>a.cell),[{x:175,y:126},{x:175,y:126}]);
assert([old.player,...old.pets].every(a=>!a.action&&!a.route.length));
assert(old.pets.slice(1).every(a=>!N.same(a.cell,a.target)));
const split=create();
for(const goal of [{x:181,y:126},{x:184,y:124}]){
 finish(split,goal);
 assert([split.player,...split.pets].every(a=>N.same(a.cell,a.target)));
}
console.log('old: stalled but idle; split: all four at planned targets');
JS
```

执行期已独立核算等价脚本并观察上述旧/新路线结果；报告内最终断言脚本另执行核对。指纹：navigation.js `347f745ad29dff7be9b249206b6a6b20b74bba958545843182db594cfc9672a4`；world-player.js `d19403cf0bf66740afc16b13d50ae0d2cb3aec37cc5f1f9b5be1aa8cdf29d9a9`；report.json `c2d61dfe5024f5c149e26e184d6b7adc0d14eab0a1d7dc9123172a7826afd12d`；packets.ndjson `a05fe0d502fe8a36ebc2a3d3317c9b848abe96bba1516bdb4a1b3391fcc1c80e`。

定位交付完毕，停止扩展研究；未声称本轮产品修复或真实闭环已完成。
