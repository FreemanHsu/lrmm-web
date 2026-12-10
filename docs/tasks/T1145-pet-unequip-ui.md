# T1145 · 口袋宠物正常脱下组件

基线e48a3276，独立树t1145/lrmm-web、分支codex/t1145-pet-unequip-ui。只新增web/pet-unequip-ui.js、tests/js/test_pet_unequip_ui.js、本task；所有日志/生成fixture/修前源码在独占var/t1145。原穿装组件和公共host/HTML/CSS未修改；未执行网络/HTTP/SQL/浏览器/服务/实服或共享缓存操作。

已读T1142完整合同、CURRENT/CONTRACTS当前头与FEATURES双队列/D11、HANDOFF授权及README/架构适用入口、T1140完整REVIEW与source-evidence直接窗口、T1129合同、既有模型/会话/UI、T1137真实原包与T1141有限根审。适用.codex/AGENTS为空，无树内额外AGENTS。T1142覆盖T1140早期“须历史普通来源”的建议：产品无需网页穿装历史，不从67推断隐藏aux，也不沿用穿装等级限制。

## 组件接口及结果

导出window.PetUnequipUI，constructor(view)保持{live,getEntry,externalBusy,itemName}；sync/event/clear/paint/confirm/cancel与仅本地busy。六节点pet-unequip-source/preview/status/confirm/cancel/receipts，source值`pocket:equipment`（例如5:0）。root负责普通页面和双向LOCAL busy注入，不能传库存/商店aggregate locked以免自锁。

只读取pet_unequip_capabilities、pet_unequip_operation、pet_unequip_operations；同名pet_equipment_operation SSE严格按kind=pet_equipment_unequip接收。旧4F事件/旧getter不会被当作本方向结果。

候选列当前口袋名、槽位、装备/item/actual duration，缺能力、当前完整统计、闭槽/空槽、未知其它装备依赖、容量/双零异常、满背包均显示禁用理由。全部开放已装槽只可可信3709；关闭槽必须空，与真实T1143准入一致。完整来源保留原origin；当前地址不同的召回派生行不错误要求兼容raw别名，已有别名必须与origin一致。原67不改写。

预览显示服务器当前首空背包，不固定回旧23、不让玩家选任意目的地。冻结完整inventory（pocket/equipment及八字段）、完整pet/角色、首空/profile、world对象、epoch/stream/entry；UUID生成后、渲染与宿主同步getter返回后，最后发送前重核。发送精确七字段，一次UUID/一次POST，无乐观移除/加背包、无自动重发/新socket/业务timer。取消预览零POST，已发只可隐藏预览不能撤回。

四段“返还物品→属性更新→装备移除→最终属性同步”各保留实际证据；两BC即使stats相同也须两个严格递增sequence，第三段后仍pending。返还完整八字段按原u8/u16/u32域接收，非零aux原样显示；hidden_source_fields_verified恒false。服务器数字kind/code保留，不猜原因。仅干净kind2/code2或255为rejected；未知/partial/conflict锁存不重发。

全量history优先自身ID，终态不可被旧SSE/HTTP或当前数组降级。sameepoch新stream保留未决锁而使旧promise失效；新epoch/entry清当前操作并只把旧结果显示为历史，不能补ACK。externalBusy只读其它本地锁，本组件busy不会调用它。

## 有限验证与原失败

`node tests/js/test_pet_unequip_ui.js`：27组；末次含可选跨层fixture命令：

`node tests/js/test_pet_unequip_ui.js var/t1145/model-public.json`

node-05-model.log为28/28通过，其中第28组实际遍历41分支、136份真实模型.public()，检查validOperation/applyOperation接受及终态拒降级。生成脚本model-public.py只读T1143真实PetUnequipIntent与现有测试fixture，使用真实PetLifecycle/库存投影，交易全部synthetic；覆盖正常同值双BC、非零aux、四种部分封账、全部明确/未知4B、部分后拒绝、新67/68、缺85/错序和错返回。T1143冻结commit ffde9aecaadc0a5d70844076d312d78d7c118ac6，模型ca0cf6cd5e8acf06fe6cb1ae7d53e2cdd6a1bac10b7376a95dc3e945735bb7be；来源指纹写在fixture与manifest。该fixture不提交到产品、不导入stub。

Node静态宠源为T1137实际789口袋5原120B及公开行；所有UI transport/收据均合成，不能称真实4D或实际返还附加字段。27组同时覆盖完整请求、取消、全库存/首空竞争、无能力/闭槽/未知依赖/低等级无历史、UUID与渲染同步重入、双向事件隔离、sharedgate无递归、晚HTTP、不同ID、旧流、未知与新entry历史。文本只用textContent。

原node-01为25/25；新增边界后的node-02因测试先await未完成POST，Node退出时未打印最终计数，明确不是完整通过。修测试为先断言发送数，再await，node-03真实25/27失败：一组暴露闭槽残留装备/完整来源字段门缺失；另一组暴露partial rejection序号可早于既有证据。修前UI保留ui-before-completeness-fix.js；补齐字段与闭槽空约束、rejection必须晚于前缀后node-04为27/27。测试runner另加有界Promise等待，避免悬空promise静默退出。node-05-model最终28/28。相邻旧穿装Node测试26/26（adjacent-equip-01.log），原组件SHA与基线一致。

首次尝试写新tree受默认文件系统sandbox拒绝；随后按已授权独占树申请工具范围后完成，属于路径权限，不是产品回归。无原业务测试失败被覆盖，没有整套默认回归或浏览器运行；root另负责正常页面、最终MRO/共享锁/实际四包与保存验收。

本任务只交有限实现与证据，真实脱下、拒绝/非原子实样、时效差异、其它item/活动宠/交换、SQL保存/收益/Windows继续欠项；不得自动再次穿上或重演T1137的4F。
