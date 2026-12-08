# T627：宠物召唤与同次自然357采集闭环

基线1917a58，仅三个新文件；root唯一实服/API/浏览器/SQL/进程/配置/共享缓存操作权。复用T616已证正常召唤规则与T618私有Run的双成员实际75/76、单actor0战斗完整结算、正常召回、一次恢复、普通拾取与关闭，不再研究已证区域或重跑准备。没有修改生产或历史报告。

输入固定T625 actual01 report SHA `b2c36ce955f20d39b64fbe57d56feb26467cdf9fddc79727ad327646acf5eb19`；原partial、ground为空及零业务写保留。report、terminal、rootproof各自绑定SHA及sourcecommit，proof绑定全资产、原包、唯一before_normal_close状态SHA和原保存格184,133。历史offline233/retry1/实际last_close与独立fresh233/retry0/last_close=null分别验证；当前sourcecommit/loaded commit、源码digest、PID、rootlease和fresh SHA全部冻结。不得借用历史terminal充当新进程前态。

本次来源为完整六pocket无active：主人Lv14/HP56/GP1302594，pocket0/resource208/Lv17/variant0/HP59/132/XP33969，无背包357。正常宠物UI唯一summon pocket0→active0，8F转换后真实BC完整状态及当前confirmed receipt共同证明；完整owner_pets事件按sequence/revision核每个前后像，非目标资产严格。新prepared_pets只替换私有T618固定Lv16门禁为可信本次Lv17/XP33969，不伪造67、HP、经验或装备。召回仍复用真实53→8E→67。

召唤后最多60秒只读等待实际BC/BD投影HP严格大于maxHP一半；无健康结果则正常recall、partial关闭，无战斗。主人半血门禁独立保留；攻击发送前再核宠物健康。至多一次当前197/entry_generation/active_generation绑定的actor0普通UI攻击，最多20秒，沿用T618完整两秒结算批；实际已死目标先处理死亡/正伤害/奖励，宠物半血不能撤销已闭合结果。

若同次真实70自然357可用，正常停止、唯一召回、必要一次生产恢复取得合法当前位置、重新绑定新70/generation并普通UI拾取；不为了审查先logout再留另次。复用本人87+85+当前confirmed receipt及全库存单槽增量证明。无掉落、有限导航失败或健康不足正常partial，不无限farm。未知经济结果只走已有owned close-only cleanup，不重发、不靠新68补旧ACK。最多600秒、40move含stop、一次summon/attack/recall/resync/pickup；不复活、不用药、不NPC、不SQL。

报告tool=T627，成功保持T615消费者所需passed/collection_confirmed、唯一pickup、before_normal_close、normal/source/assets flags及terminal；root在消费者显式增加T627。恢复位于拾取前，post_pickup_save_verified=false；不声称拾取后重登保存、SQL保存、概率分母或70协议归属标签，也不声称任务2已提交。

## root执行

`--continuation-report/--continuation-terminal/--continuation-proof`分别读取
`docs/evidence/t625-leaf-pickup-actual01/report.json`、`docs/evidence/t625-offline-final-state-01.json`、`docs/evidence/t625-root-verification-01.json`，每项配`-sha256`；`--continuation-source-commit`为实际T625冻结提交。

当前独立`--offline-state/--offline-state-sha256 --before-epoch 233`、`--source-commit/--loaded-gateway-commit/--source-digest/--gateway-pid`、`--root-lease/--root-lease-sha256 --exclusive-root-lease`全部必需。先`--preflight-only`，再换为`--execute-pet-collection-cycle-live --output var/全新目录`。`--help`与`--print-source-digest`完全离线；子任务未执行真实preflight或创建真实执行材料。

## 离线验证和清理

`python3 -B -m unittest discover -s tests/unit -p test_pet_collection_cycle_live_driver.py -v`：15项通过，0.804秒。直接读取T625公开报告/根证及复用T618 actual02死亡先于半血专项；合成PetLifecycle 8F/BC/BD前后像、正常召唤收据、缺事件和非目标资产、真实状态等待、source/lease/fresh隔离、一次预算、完整success/partial及未知recall关闭分支均覆盖。浏览器仅Mock，合成结果不是新实服证据。未重跑已由root完成的默认回归。

本任务无必要私有var产物。交付后停止使用工作树；root在里程碑验收集成后核补丁等价或实际集成记录、clean及无未归档独有材料，再清本树和临时任务分支，保留未验或活跃成果。没有更改main推进方式、推送或删除历史。
