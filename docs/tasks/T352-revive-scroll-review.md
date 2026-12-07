# T352 — 8115卷轴完整接线独立审查

2026-12-07；基线 `b93f9b879cbfc692a2706d7724e4bc612d806efb` 加当前未提交T348–351及root集成。只新增本文，未改生产或他人测试，未运行网络/SQL/网关/缓存或消费物品。已读CONTRACTS卷轴合同与T348–351任务；复用root已报告34 Python/18 JS通过，不重复跑全套经济/区域验证。

## 已修复并复核：P2 共享锁结束后卷轴入口可能停留在禁用状态

位置：`web/world-player.js:310–313` 新增paint传播；相关触发点 `web/npc-ui.js:23`，卷轴门禁 `web/pet-revive-scroll-ui.js:27–32`。

正常关闭NPC对话时，`NpcUI.run()`保持busy直到HTTP finally。若 `npc_session(status=closed)` SSE先到，world-player事件链会重画卷轴；此时npcUI.busy仍为true，卷轴物品选择框被禁用。HTTP成功返回后，NpcUI.run把busy设false，但只调用自身paint。当前world-player只包装卷轴、付费复活、奖励及物品转移的paint，NPC的finally没有任何路径重画卷轴。因此共享锁已解除且卷轴 `gate()==''`，选择框却仍disabled。静止场景若无下一条业务事件，用户无法紧接NPC交互使用卷轴，需要刷新或无关事件解锁。

本问题不产生重复C3或资产绕过；后端仍保守串行。但它阻碍本次要求的正常入口闭环。root现已按建议修复，独立复核通过；以下保留原缺陷证据。

必要修复：将NPC及同类局部共享busy/flight来源（特别是shop.closeFlight）的paint或finally向保存的**原始**scrollPaint单向传播，确保状态解除即更新卷轴控件。不要从这些paint调用已包装的petReviveScrollUI.paint，因为后者会回调starterRewardUI.paint再调用兄弟paint，形成循环。新增小型离线测试覆盖SSE关闭先于HTTP完成，以及锁消失后无需额外事件就启用选择框。

### 最小离线复现

使用生产UI模块、T350已有合成DOM/transport fixture以及当前world-player原样paint包装切片；没有网络，唯一POST为未执行网络的fixture Promise。没有落盘脚本或新增测试文件。

```sh
node <<'JS'
const fs=require('fs'),path=require('path'),Module=require('module');
const filename=path.resolve('tests/js/test_pet_revive_scroll_ui.js');
let source=fs.readFileSync(filename,'utf8').split('const tests=[];')[0];
source=source.replace('return {ui,w,live,node,calls,choose,event,',
                      'return {ui,w,live,node,calls,choose,event,context,');
source+=`
(async()=>{
 const x=setup(state(),true);
 x.w.starterRewardUI={paint(){},busy:false};
 const integration=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');
 vm.runInContext(integration.slice(integration.indexOf('const starterPaint='),
                                   integration.indexOf('function loop(time)')),x.context);
 x.w.npcUI.flow={dialog:{request_id:'dialog-1',text:'test',options:[]}};
 const pending=x.w.npcUI.run(()=>x.w.npcUI.close());
 const e={type:'npc_session',epoch:3,
          state:{dialog:null,pending:null,uncertain:false},
          result:{request_id:'dialog-1',status:'closed'}};
 x.w.npcUI.event(e);x.w.shopUI.event(e);x.w.petReviveUI.event(e);x.ui.event(e);
 assert.equal(x.node('item').disabled,true);
 x.calls[0].resolve({closed:true});await pending;
 const observed={npcBusy:x.w.npcUI.busy,scrollGate:x.ui.gate(),
                 itemDisabled:x.node('item').disabled,postCount:x.calls.length};
 console.log(JSON.stringify(observed));
 assert.equal(observed.npcBusy,false);assert.equal(observed.scrollGate,'');
 assert.equal(observed.itemDisabled,true);
 x.ui.paint();assert.equal(x.node('item').disabled,false);
})().catch(e=>{console.error(e);process.exitCode=1});`;
const m=new Module(filename,module);m.filename=filename;
m.paths=Module._nodeModulePaths(path.dirname(filename));m._compile(source,filename);
JS
```

审查时退出0，输出：`{"npcBusy":false,"scrollGate":"","itemDisabled":true,"postCount":1}`。手动调用原控件paint立即恢复，定位为重绘传播缺口。修复后应将此复现的末尾断言改为HTTP返回即 `itemDisabled===false`，不保留手动paint救场。

## 已核对的关键路径

- T348固定C3/01与单只8115语义；T349已证纯模型不写资产、不发送。session严格七字段、完整当前public item/source/gold、完整owner/inventory/role前像；request_lock内登记唯一pending、ID缓存不驱逐，同ID同意图返回已有结果。Connection写锁guard再次核context/全前像/共享门禁并更新RX floor，只有一次send_guarded调用。
- Standalone实际owner事件通过现有生命周期投影后传真实before/after，85/68/BE/owner装备包在投影前捕获库存/金币。remote装备不进入owner卷轴证据；每包末尾continuity检查未观察状态变化。A4本身不完成；真实源85严格减1后才确认，count1仅mode0清槽。6E无法apply重演时保留真实主人投影后unconfirmed恢复，不伪造A4。
- 反序、部分、异常余额/库存、未知发送与超时封存结果；phase失效封存pending。恢复绑定旧epoch/client/world/zone/entry与owner context；旧drain和timer不能中断替换连接，确认优先于迟到发送错误。取消继续重抛CancelledError。不回退物品/宠物、不退款、不重发C3。
- 既有check_shop_idle扩展经动态check_pet_revive_idle锁住卷轴，卷轴guard显式调用父类复活门禁避开自己的reservation，再校其它共享操作。已检查召唤/奖励/NPC/移动入口接入的公共门禁；无新宽松物品API。
- UI只在明确确认时提交；完整前像、epoch/stream/context守护、取消零请求。busy getter只看自身，paid revive聚合scroll busy不会递归；SSE/snapshot决定收据，HTTP confirmed不制造游戏结果。当前request按完整operationKeys匹配，多标签先恢复自己A终态再接受最新B；坏列表/缺A不能用B解除A锁；prior_session仅旧epoch历史。终态与superseded ID防止迟HTTP/旧收据倒写。
- live-connection新增事件白名单同时限制当前epoch与ready，world-player已接构造、sync、event、clear及正常页面script。上述P2之外本轮未发现新的双发/假成功或跨epoch归属缺陷。该结论是有限源码审查，不表示不存在其它缺陷。

## 审查指纹与限制

审查时六个文件SHA256：

| 文件 | SHA256 |
|---|---|
| gateway/pet_revive_scroll_session.py | b3875531fa45f46c21e12b70a4e69e736bbabe3db133889f4a3cd59184122169 |
| gateway/standalone.py | e5d47323e3a0c58dc2a68e2b648a5f1aaa4caeebfbf6dc01b30e09c95c5b47af |
| web/pet-revive-scroll-ui.js | 83cba1b03a2682930176de0a91874b8db91dd0484f03975be0b3376999d4b826 |
| web/pet-revive-ui.js | a3a6a5a2641e28a84113aa529a5069efaed079e0abae1390544d193a443210a7 |
| web/world-player.js | 7384dfa973afb26a1201ae56b88905af9d3178fe8cf9194a204705c778e5838e |
| web/live-connection.js | c84193b521c5934f13ab397bdd7648077228b078343433b07e6c8d0dda6f4760 |

尚未运行实际Chrome完整页面、真实C3/A4/85、服务器静默失败/断线、重登或SQL保存验证。地图/私有角色限制继续由服务器决定，当前公开数据不能保证接受。新增JS被现有web忽略规则覆盖，提交时应按T350说明显式加入；这属于交付检查，不是运行时缺陷。root收到P2定位及最小复现后负责修复，本文不越权修改生产或测试。


## root修复后的独立复核

root已将world-player末尾NPC/shop/pet/paid-revive/inventory/gameplay各自paint包装为自身paint后调用保存的原始scrollPaint。scroll自身仍可fanout到starter及兄弟；兄弟只调用原始scrollPaint，不回调包装scroll.paint，源码核对不存在这条传播链的循环。

重新执行上文实际NPC.close Promise/先SSE后HTTP的同一离线场景，仅将最终期望改为`itemDisabled===false`并删除手动paint步骤，退出0，输出：`{"npcBusy":false,"scrollGate":"","itemDisabled":false,"postCount":1}`。证明实际NPC.run finally完成即可恢复卷轴入口，不依赖下一包或刷新。只重跑此具体复现，没有重启已通过验证。

另已读取root新增第19组生产包装切片测试，覆盖NPC、shop、pet、gameplay、inventory五类共享busy状态结束时的局部paint；复用root所报19组全部通过。root另报告paint修复前完整2903 Python/76.556s及全部配置JS通过，本审查未再次执行全套，也不将其当作修复后的完整重跑证据。

修复后指纹：`web/world-player.js` SHA256 `66a437da98d28950628593f85a7f1a9fa0cf1ea337299be2bb086842cbb49128`；`tests/js/test_pet_revive_scroll_ui.js` SHA256 `7b0d19ff3f9e1b83396a59ca7c6a00d6ca6d04ba8fc9adf75adb827c438bad8b`。上表保留缺陷时的指纹用于重现历史状态。

最终本轮结论：唯一已复现P2已修复且独立复核通过；本审查范围内暂无未解决阻断项。root正在另行核验真实Chrome窄屏390px溢出，未纳入上述代码/Promise专项通过声明；实际服务器使用与恢复持久化仍未验证。
