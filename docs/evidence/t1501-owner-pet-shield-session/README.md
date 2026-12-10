# T1501 · 主人对宠双技能会话候选

基线 `33f4502492714e10361dbc672b87161539d7d038`。只在var/t1501写候选/测试/证据，未改公共源、client/Standalone/UI、缓存、分支或提交。无现场权限或游戏结论。

## 冻结交付

- `candidate/gateway/owner_pet_positive_session.py`：SHA `b592d14b7fd08dc7a071c6620867ef97f153d6548bc9773ea783d0ed2fa8fbcf`。
- `candidate/tests/unit/test_owner_pet_shield_session.py`：SHA `ad0b03cb53fd94d3922e19adf497c1db75ff3d75a9bc9102c0e725a7b1241a60`，9组新增真实会话检查。
- `candidate/tests/unit/test_owner_pet_positive_session.py`：SHA `c514d9df43e65a523a96f1b15b66fc92037599d06286f9254ecf8643b51efc38`，root批准仅PositiveBridge显式覆写plural-provider委托base旧单provider包装，原18测试断言不改。
- `candidate.patch` 对三个文件给最小差异；不含T1500依赖副本或共同源。

旧 `_owner_pet_positive_profile()` 与单capability原函数保持；新增base `_owner_pet_positive_profiles()` 只包装该旧provider，默认仍关闭。复数capability只接受list长度0..2，完整精确已知profile，唯一且2/7定序；非法即空列表，不回退。可接受合法单项子集，返回独立副本。

API expected仍精确skill/level/mp。只有封闭(2,7)/(7,5)，真整数与选定成本校验在request_lock内；目标六字段、完整前像与真实已学等级保持。selected profile存于operation.frozen.profile，预约/实际write/连续性都按本操作skill/level重核provider与完整前像。实际write才重建pure/RXfloor并占共享主人4500/7000CD；新7显式传sender skill=7,level=5，旧2仍不传这两个kwargs。没有新锁、timer、owner、宠效果表或恢复管线。

同ID重用仍必须完整同意图/同角色；跨技能同ID拒绝，包括entry reset清缓存而last_skill_operation被另一kind覆盖后保留history。既有owner自然更新、PetLifecycle完整before/after、未知停止与仅旧zone恢复逻辑不改。仍只result_observed、effect_observed=false。

## 依赖与根接点

T1500独占冻结纯模块真实副本 `dependency/owner_pet_positive_intent.py`，SHA `61d6427a5320e54e5c4ae2f82ed50c442f52783f8053c8928278a6f2ab391ca9`；仅测试装载，无stub替代，不随patch重复交付。需要该模块新增封闭selector与constructor kwargs。

root负责client sender kw-only skill/level交真实codec、Standalone两可信provider与新state字段、UI/API及完整公共接线。root双provider无需因旧单provider变None而全部关闭；旧单字段与新复数字段是分开接口。候选原18测试专用PositiveBridge明确代表legacy单provider host，不冒充新Standalone的双provider撤销测试。

## 有限验证与原失败

`check03.log`：当前真实Standalone MRO加载候选session与冻结纯模型，原18+新9共27组全部通过。使用真实权威on_packet/reducer、PetLifecycle、共享request_lock、Connection.lock和GameClient私有guarded sender，writer/identity为明确synthetic。新测试只在尚未交付公共sender kwargs处提供薄adapter，转调实际 `_send_self_skill_guarded` 与真实codec；不伪造收据/资产/MP结果。新双provider的根生产投影和真正公共sender最终由root integration检查。

新9组核能力类型/唯一定序/未知与改值拒绝、旧single/base包装保持、两证双序/50MP/7000CD及真正drain内回复、错技能99不作证、旧60成本用于7时conflict、2/7双向共享CD与旧sender空kwargs、跨技能ID及清缓存history真实排队锁内拒绝、排队provider撤销/4A换级零写零CD、发送后provider改值冲突不改收据成本。原18仍覆盖全三槽、旧两证顺序、自然owner/pet更新、错槽/45、queued宠/MP/zone变更、完整before/after、共享锁、超时/晚drain与恢复历史。

`check01.log`保留首轮25通过/2失败：root并行加Standalone plural后，旧测试仅关闭single不能表示全局撤销；按root授权新增legacy fixture覆写，没有改产品逻辑。第二个新反例在7完成后MP40不足旧2成本60，先被合法MP门拒绝；改为实际owner BD自然上升90后再验证history拒绝，未放宽任何MP门。

`check02.log`另用共同基线完整Standalone Git blob（`dependency/standalone-base.py`）隔离加载，原18源不改+新9通过，验证旧host兼容。`check03`才使用当前Standalone和授权旧fixture更新；二者范围分开，不混称某次全回归。首轮后产品候选文件未变。

`checks.json`与`source-sha256.json`记录有限范围及依赖；源码未执行网络/认证/SQL/浏览器或VM。没有实服发送、宠效果/收益、跨entry生命修复或保存声明。候选已通知root，后续停止修改待验收。
