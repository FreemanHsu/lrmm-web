# T1375 · 普通807有限资产与原包守卫

基线 `3e056a43a98c247c29b73c92cd39d7c9bb648ae9`，仅新增 `tests/browser/dye807_assets.py`、对应 unit 与本交付说明。无认证、HTTP、浏览器、SQL、服务或共享缓存操作；没有修改公共 helper、产品 provider 或旧任务树。

## 接口与证据

`Dye807Assets(fresh, rows)`、`.observe(state, rows, requests=())`、`purchase_proof(before, after, body, rows)`、`dye_proof(...)` 保持冻结接口。实例 `.purchase/.dye` 初值 None，由调用方明确赋入验证完成的 proof；每次 observe 都从原 rows 重算并逐值核同。proof 精确五键 `before/after/body/receipt/raw`，保存完整原前后像与原捕获行，不把本地重放 ordinal 称为网关 skill_rx_seq 或 outbound 捕获。

复用 CounterLearning 的有限时界/46精确双捕获、完整入图解析、主人自然 BD 和结构检查；实际 PetLifecycle 重建六宠全 decoded/origin/generation/revision，所有120B同entry严格，新entry仅已证96..99例外且报告真实 before/after/offsets。公共 helper 不改。结构检查中 map/shop.catalog 在私有比较副本适配；原 state、原 raw、收据未修改，新模块另核真实057/111及当前完整9C。

以原66重放完整14stats、经验、free_points、预算、金币、外观、全部身份字段；75只更新原 standalone 的 latest（不伪造 player.cell/预算或以时间推到达）。新66先核上一代最后状态和尚未进入最后快照的 BD 尾；任何旧代行晚于新66持续拒绝。每次观察保护完整技能（含3lv0）/SP8/任务/合成技术/全部背包装备/六宠，8326 duration10800及其它 duration 均无豁免。

正常283转图复用 `npc300_guidance_flow.transition_proof` 的当前A7/选择2、原B0、66/67/68/43计数、epoch、transport、碰撞代次、到达框。历史T1068的直接B0是事实，不据此自行禁止既有 helper 已证明的合法 B1 handoff；B1有无必须同时符合原64/65计数与实际transport，新认证只由root核。本轮synthetic测试普通B0，不声称新B1实际验收。

普通购买绑定当前NPC66完整新9C（保留重复807目录行，不去重、不固定槽价）、真实 OrdinaryPurchase、首空完整807记录和85→BE。染色绑定这次已购源与真实 DyeItemUse，要求唯一FC23017+85清槽，允许原模型两种先后顺序；新66/68不能补旧ACK。部分、额外经济包、错源、错代、重复写、未知路径均停止。

24总移动/每代12、600秒、唯一购买≤500GP/唯一染色/一次完成态恢复仅为本次有限验收预算，不宣称原规则。requests是root全表：首个fresh observe可按root明确形状冻结已完成的 login/select 两行（无凭据）；离线可冻结空前缀。以后逐字保持并拒新增认证，该日志不是认证成功证明。root负责实际所有权/写前锁/正常退出；本模块不授权登录或重试。

## 离线检查与原失败

历史前像直接读取归档 T1360 `recovered` 849 与原 packets，非新的执行依据。转图/购买/染色/恢复为明确 synthetic；购买依赖 root 已冻结 T1374 的真实单文件 provider 独占副本，SHA `72d9dd4a94fb4a07e0c23e3aeb29b69123f41902f64dc0adfa9c82fa464364a6`，不提交副本、不替换树内产品。

命令：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=var/t1375/provider-overlay:tests/browser:gateway python3 -m unittest discover -s tests/unit -p test_dye807_assets.py -v`。最终 `var/t1375/unit-06.log` 八项通过：历史全entry；两种染色顺序完整链和恢复；85/BE/FC缺证；全部旧资产/8326与MP等拒错；实际75/禁止伪到达；旧代BD尾的新66回退即使后来回复也拒；认证前缀/持续retired尾；缺B0/错代/错误选择与未知请求。

原 `unit-01.log` 是synthetic夹具误要求未捕获CE的 StopIteration，`unit-02.log` 是夹具漏加独立43；修复夹具后通过，未放宽产品或原包门。03/04/05通过日志保留，06为最终文件。首次工作树写入受文件沙箱限制未发生写入，随后按已授权独占范围完成写入。完整源与产物指纹留 `var/t1375`。

本交付仅待root顺序集成与真实flow组合，不能称807已购买/染色/保存、Windows一致或活动宠生命回退已修复。
