# T1131 · 口袋宠物装备会话

基线 `0dc38f2a`，分支 `codex/t1131-pet-equipment-session`。按T1129共享合同，仅新增pet_equipment_session.py、本unit、本task，独占var/t1131。root负责Growth MRO/provider/API/状态和实际原包接线；没有改公共文件、其它树、服务或运行环境，没有网络/HTTP/SQL/浏览器/游戏操作。

## 会话与接线

`PetEquipmentSession(EquipmentSession)` 沿init/reset/invalidate_shop_purchase管理独立pending/256个请求收据/当前及同角色历史/context/uncertain。八字段API参数和safe request ID严格核对；同ID同完整意图只读返回，异义拒绝，不淘汰旧记录。默认 `_pet_equipment_profile` 返回None，能力关闭；内部注入必须逐字段精确等于T1128可信3709的49数值字段与configuration_profile，不能只借item/profile名字授权。

实际普通源count1、四附加值0、正u32时长，完整八字段相符；当前完整存活state0口袋、统计当前、等级合格，只首个已开放item/duration同时0的槽。沿现有 `_equipment_ready/_sale_ready` 核完整宠/技能/库存/金币入图屏障、owner归属、健康角色、权威静止与无战斗/移动/物品/对话。冻结全部生命周期、库存、角色、选角slot/name/type、地图/技能/任务等，实际写锁内再核并以真实RX floor重新构造T1130 intent；payload固定4F三个槽位，原source duration不换算。

所有新业务共享门复用动态 `self.check_shop_idle()` 与 `check_skill_idle()`，不复制旧Equipment的较短列表。只有同步检查期间以私有令牌引用**当前pending确切对象**，自身check才豁免自己的预约，finally恢复；不跨await，不豁免Growth/旧装备/复活/合成/仓库/技能等任何其他owner。旧Equipment私有 `_equipment_other_idle` 从Equipment之后进入super，原本跳过新mix-in；新类只覆盖该门先查pet pending/uncertain，再super，保留旧装备自身预约豁免。这是root明确补审的反方向互斥，不另造锁栈。

root在正常投影之后调用 `observe_pet_equipment(body,before,after,gold_before,gold_after,inventory_before=...,inventory_after=...)`，随后每包调用continuity；解析/投影失败调用abort。before/after必须真实PetLifecycle，前像必须等上次完整观察、后像必须等当前world，实际库存/金币及owner角色由既有parser/纯模型互证。合法非目标活动统计允许正常更新连续前像；漏包、伪after或未观察资产变化不能确认。只有T1130三证终态confirmed或干净已知4B rejected释放；其它终态锁存并仅复用当前仍自有context的set_phase/zone abort恢复，无重发。

发送和结果各3秒。实际Connection写锁检查前后出错/超时/取消为未确认，三证已确认后迟drain错误不能降级。历史终态不受迟timer改写。外部set_phase先撤owner/entry再调用invalidate时，仍属同epoch/client/world/zone则发布封账未确认；新world/zone不发布旧状态。reset只向同角色显示prior_session历史，不从新67/68补旧ACK。

## 有限验证

使用已有历史入图fixture、真实Standalone继承链、GameClient.send_guarded/Connection.lock、OwnerPetSession和真实T1130模型；交易4F/85/4E/BC/4B全为synthetic。测试类按C3把新会话插到Growth与Equipment之间；临时host shim仅把尚未公共接入的原包交给真实投影/观察方法，没有模型替身或替换共享锁。

命令：

```sh
PYTHONPATH=/Users/jun/.codex/worktrees/t1130/lrmm-web/gateway python3 -B -m unittest discover -s tests/unit -p test_pet_equipment_session.py -v
```

`var/t1131/session-04.log` **15项通过**。覆盖真实单次写/三证/原67与actual duration保持、全部49配置与默认关闭、完整字段/副本/同ID异义/256上限、Growth等共享owner和finally令牌、Connection写锁最终源/宠/身份/profile/位置变化零发送、真实RX floor、非目标活动BC、拒绝释放/部分冲突/未知4B、发送与结果超时/取消无重发、三证先于drain失败、外部phase封账、迟timer与zone替换隔离、未观察库存/伪造生命周期后像。新增旧equip_item反向检查：petpending时零旧发送；干净拒绝释放后真实旧equip_item可正常pending且只发一帧，原自身预约未破坏。

只读依赖T1130提交 `e14cfac5900cd2d4cd70b14bffe5a703207401f5`，模型SHA `1b1f1c9256c0de5126af6c92c7583de43259c0da60400ae0a13a640084df41cd`，作者确认整个测试期间模型未变。root另在真实公共dispatch运行自己的窄测，本交付不冒称代跑。未重复无关默认全仓或数万边界。

原失败 `session-02.log` 1项保留：新增外部phase检查发现内部receipt已unconfirmed但同属world公开operation仍pending；修复只补同属上下文同步发布，`session-03/04.log`通过。`session-01.log`原12项通过也保留，不改写旧日志。没有真实装备结果或收益/保存结论。

## 验收边界

root须顺序集成T1130→T1131，并接Growth父类、可信provider、精确API、能力/收据/SSE、4E/4C/3D/4B/口袋BC真实投影和每包完整前后像/continuity/错误abort；正常UI/双向全链回归与加载/实服由root独占。新树未加载，不能将本测试称当前服务器支持穿装。T1127的4C保留stats_current语义不改变；任何生命变化仍保留原事实，不能洗白活动宠持久性债务。有限提交后停止待根审。
