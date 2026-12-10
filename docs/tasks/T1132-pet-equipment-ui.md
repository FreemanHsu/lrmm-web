# T1132 · 口袋宠物穿装正常页面组件

基线 `0dc38f2a`，独占分支 `codex/t1132-pet-equipment-ui`。按 [T1129冻结合同](T1129-pet-equipment-shared-contract.md) 新增 `web/pet-equipment-ui.js`、`tests/js/test_pet_equipment_ui.js`、本任务及独占 `var/t1132`。root派工后明确修正测试位置为既有tests/js，未改公共合同。未触及world-player/HTML/CSS/LiveConnection/manifest/shared cache；由root公共接线及正常隔离Chrome。

## 接口与行为

导出 `window.PetEquipmentUI`，constructor(view)：live、getEntry()、externalBusy()及可选itemName(id)。getEntry需返回当前正safe entry_generation；externalBusy只读其它owner本地锁，缺失/非false保守禁用。busy只读本组件flight/request/unknown/未决收据，绝不调用外部门。公开方法sync/event/clear/paint/confirm/cancel符合合同。

七个DOM id固定 `pet-equipment-{source,target,preview,status,confirm,cancel,receipts}`；source/target为select，其值分别是背包/口袋槽的十进制数字字符串。两个onchange完成纯预览，取消零POST。disabled option保留原因；全程textContent，物品/宠物名不作为HTML。正常玩家进度显示背包物品、宠物装备、宠物属性，不暴露协议包号；服务器kind/code保留供核对，不推断拒绝细分原因。未展示经验10%实效或保存结论。

仅可信普通3709单件、实际正u32 duration、四附加值0；完整存活口袋来源、generation/projection_revision/stats_current、origin/raw一致与14stats/三装备数组，首个开放且item/duration双零的槽。完整公开pet/item原样复制入精确八字段API。派生current装备允许不同于旧origin装备尾，不改写120B或伪造新67。额外活动宠不禁止。

确认冻结epoch/entry/stream/world对象/map/角色{name,type,entity_id}、完整player/来源/目标/profile。UUID之后、paint/host getters之后、真正post前同步复核；自有请求token必须仍在位，仅豁免本组件预约，不豁免其它owner。无乐观资产改写、自动重发/买入/召唤/脱下/恢复业务。

收据严格基础字段及可选prior_session:true，成功观察仅按85→4E→BC非负safe序号严格升序和完整冻结意图接受；成功证据不可撤回或换值，终态不降级。未知4B可unconfirmed、部分后4B可conflict，known rejected保留实际kind/code且无消费才解锁。完整history优先本ID，同epoch全量替换不降终态；新(epoch,entry)的prior_session只历史，不补旧ACK。同流SSE终态先到时晚HTTP不能回滚；旧stream/world promise不修改当前文字。已发送后cancel/clear只关闭选择，不解除未决锁。unknown保持锁，由host正常同步/新entry处理；组件不调用自动refresh。

可观察 `choice`（data.item/pet/profile/equipment_slot/player）、operation、flight、request、unknown及只读busy供root正常页验证；无自造事件系统。

## 有限验证与原记录

```sh
node tests/js/test_pet_equipment_ui.js
node tests/js/test_equipment_ui.js
node tests/js/test_pet_revive_all_ui.js
node var/t1132/model-compat.js
```

- 新增24组首次ui-01通过；最终ui-03仍24/24。覆盖正常预览/取消/唯一精确POST、无能力/未完整/死宠/闭槽/满槽/等级、额外活动宠、完整来源与代次变化、UUID/渲染同步竞态和重入、外部门无自锁、有序三证/缺证/拒绝/未知/异ID、完整history/终态/新entry/旧流。
- 历史785原口袋0完整record仅为来源fixture，SHA `602212afb7df11bfebd9b1c1e3ff662d2a62c28bca9ed8c4a27262e5a535f10b`；3709与交易全部synthetic，无实服穿装。
- root提供真实T1130 PetEquipmentIntent.public()原件：pending、源观察、装备观察、完整确认4份均被真实UI validOperation/applyOperation接受；终态后3份旧pending均拒绝。未手拼这4份收据。原fixture SHA `fcb36b7271a89fd196ae74908a4b754283b9e4311aad3ac523c88ef33703b9f9`，生成模型SHA `1b1f1c9256c0de5126af6c92c7583de43259c0da60400ae0a13a640084df41cd`（当时模型尚未根审）；描述/原件/可复现脚本均保留var。该兼容检查不代表模型全部异常分支已验。
- 旧EquipmentUI24组、旧全体复活30组通过；无整套回归。根审仅要求调整正常玩家文字，最终重跑24组及4真实收据兼容通过；只同步一条显示文案断言，所有业务断言保持。
- 此轮实际测试没有失败；语法日志、ui-01/02/03、model-compat-01/02、旧组日志均原样保留，不虚构原失败。root提供source描述中的旧系统Python缺playwright是fixture生成者环境记录，本组件未运行Python浏览器或忽略错误。

最终UI SHA `320e447587c1877498996821a04089e2808e47aee0ee71d6da17daa55fa941af`；测试 SHA `8e9b8853dc48a6c24190a033f0db430c4dc7b9dbb9c45bedbb0d3774ca44f78c`。完整产物、日志、源合同指纹及提交号见 `var/t1132/delivery-manifest.json`。

仅限定组件交付待根验；无网络/HTTP/Chrome/SQL/服务/实服权限行使，没有shared cache改动。正常页桌面/窄屏、真实三证、恢复、原装备timer/vital回退和保存欠项均不由此关闭。
