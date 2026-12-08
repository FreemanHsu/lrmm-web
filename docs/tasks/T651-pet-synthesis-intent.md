# T651：普通无材料宠物合成纯模型

2026-12-08；基线55c0646，工作树t651、分支codex/t651-synthesis-intent。只新增本报告、gateway/pet_synthesis_execution.py及tests/unit/test_pet_synthesis_execution.py。交付待root验收，不是完整合成、实服随机结果或恢复保存验收。没有API、send、web、standalone、SQL、配置或共享缓存修改，没有实际发送A0、资产消费或客户端操作。

按当前推进重心复用T646及生命周期，不重启已有验证。费用和有效组合仍由root验证profile提供；当前六宠全sex0，不能据此模型宣称当前已可执行。

## 接口

```python
PetSynthesisIntent(
    request_id, main_slot, sub_slot, lifecycle,
    expected_main=..., expected_sub=...,
    service=..., expected_service=...,
    profile={"result_resource": ..., "main_base_level": ..., "sub_base_level": ...,
             "min_loss": ..., "loss_span": ...},
    fee=..., gold=..., sequence=...,
)
intent.payload
intent.public()
intent.evidence()
intent.observe(body, before, after, epoch, sequence,
               gold_before=..., gold_after=...)
intent.finish_unconfirmed()
```

- `lifecycle/before/after`严格为PetLifecycle；expected_main/sub是完整snapshot records行，包含generation和projection。JSON严格类型相等，不能只传hash、generation或世界行。完整双源、所有非目标owner宠与retired容器冻结；主副槽必须不同、存在、storage1、当前完整原始67、variant0、不同sex且无装备。派生记录、retired、低于基础等级都拒绝。
- 完整service与expected_service严格相等，必须pet_synthesis/mode1、npc0..63、税u8、resource非零u16、request_id及revision有效。费用为外部已经核实的u32，fee<=gold；不从C2取价格，不计算或猜测税公式。
- profile严格五字段，结果资源及两基础等级为正u16、min_loss/loss_span为正u8。profile完全冻结；禁止零扣级或零span的未知扩展配置。它不是HTTP客户端报价：调用方必须从经核实的当前配置/配方/C2建立，并在真正写入前再核双方源和当前服务。结果资源不是客户端选择服务器结果。
- request_id沿既有1..80位ASCII字母数字/下划线/连字符。sequence是当前连接发送前RX floor，不早于owner lifecycle最近事件；epoch/sequence为非负safe integer。纯模型不保存跨请求去重表。
- `synthesis_execute_request(npc,tax_ratio_raw,main_slot,sub_slot)`只编码7B `A0 npc tax main sub 50 50`，材料固定十六进制50。不可变payload只是已验证数据，不是发送或授权。
- `parse_synthesis_execution_result`只接受7B完整A3或精确3B `A3 00 00`。完整字段result_resource:u16LE/slot:u8/skill:u8/skill_experience:u16LE原样保留；完整result0表示random_failure，正值success。短包只有tax_rejected，不补零字段。其他短包/尾随字节均报错。
- public深拷贝返回冻结请求元数据和profile，不生成扣费后余额或新宠。evidence深拷贝返回status、实际A3结果、观察到的两源效果、实际新67行、gold_observed；不是永久serial或存档证明。

## 有限原源码复用与新增解释

证据全部已跟踪于docs/evidence/t646-pet-synthesis-contract.json；本任务只查看其有限归档窗口，没有新增全程序扫描。

- 成功移除main再sub：MixCore 080cbbee..080cbc0d；随后AddMyPocketHench返回ax存入[ebp-1a54]：080cbc32..080cbc48；A3 slot从该变量低字节发送：080cbe72..080cbe84。因此成功A3必须对应实际新67槽，不能假设等于main，也不由客户端指定目的槽。
- 失败从原main字节[ebp-1a5d]复制到同一A3槽变量：080cc12e..080cc149，result变量同时置0。因此失败A3 slot应为原main，包括main已经删除的情况。
- NpcMixCore 080cc29e..080cc2c1传递两个bool=1。失败SetFailMixCore 080a2fed..080a303a因此走state1、HP/MP清零、按新等级SetExp；不会误用非NPC另一布尔分支的HP截断行为。
- 失败共享同一扣级量，逐源检查扣级后非正或低于对应物种基础等级则传0：080cc003..080cc12e；SetFailMixCore 080a2f04..080a2f56把0转为真实移除。保留宠由080a303f..080a306b发送完整67。
- 资产效果发生后调用SetAsyncGold：080cbca1..080cbccb，最终完整A3：080cbe47..080cbeca。技巧经验+2/+1且封顶9999：080cbc61..080cbc8c、080cc136..080cc149、080cc171..080cc17c。本模型拒绝A3经验超过9999，但不计算技巧投影或假设技巧索引域。

## 确认规则

接收实际生命周期事件先由生产owner归约，模型在副本上复演同一包，要求完整后态相等；BE/A3前后生命周期必须完全未变。新鲜畸形包、错误epoch上下文、不匹配复演会原子抛ValueError，不能提交半份证据。旧epoch和重复接收序号在解析前忽略。

普通已证顺序为主源效果→副源效果→成功时新67→BE→完整A3。先到A3、BE提前、源顺序相反或出现额外owner事件均保守conflict，不靠后来补帧修复。未知owner包不能加强归属；无法解析时调用方须终结并恢复。

成功要求两源各一条实际91、随后实际完整普通新67，其resource匹配可信profile且落在实际空槽；其余宠物保持。BE必须是精确gold_before-fee，最后A3正资源/profile/实际67槽一致。新宠的等级、属性、性别等全部来自真实67，不拷贝源宠造结果，不用record hash当永久身份。

失败要求两源各一条实际91或完整失败67。失败67的resource、sex、name与对应源相同，variant1、HP/MP0、无装备；当前等级必须符合配置基础级别和C2区间。枚举区间内候选loss，并为两源求交集：保留源满足new_level=old_level-loss>=base且>0；删除源满足old_level-loss<base或<=0。两源必须有共同loss，不能把独立的不同扣级拼成结果。BE精确扣费及完整A3 result0/main slot齐备才confirmed；失败两删同样合法，不能默认“总保留双宠”。未暴露的mixnum或永久serial不在本模型核验范围。

BE按绝对余额处理：扣费前相等初始余额不作为结果；实际预期余额重复不重复扣款；正费已经观察扣款后回到初始余额为conflict。零费仍必须在双源效果后真正收到等值BE。任何非BE事件中余额变化、隐藏owner revision/record缺口均冲突。

短税拒绝仅在双源/新宠/扣款均无效果且余额保持时返回rejected；有部分资产证据则conflict，绝不展示随机失败。静默、仅一源、仅双源、仅新宠、缺BE或缺A3由finish_unconfirmed锁存unconfirmed。confirmed/rejected/conflict/unconfirmed均终态锁存；之后真实资产仍由外层独立应用，新入图不倒填旧收据，不重发/退款/回滚。

## 适配器必须完成的范围

模型的confirmed仅指上述owner宠物+金币+A3可见结果，不能直接替代整笔业务最终发布。root需要在确认前核：

1. 当前同一client/world/zone/entry、完整入图屏障、type4 NPC实体/可达距离、当前服务/税revision、当前查询双源generation和C2有效率、配置有效配方/门槛及profile来源。请求写锁后再次检查；C2不含价格。
2. 所有BE/A3与主人宠物事件的连续归属，不漏掉包；新66/67/68只能描述新epoch当前资产，绝不能传回旧intent。关窗不释放已经发送经济操作的锁。
3. 整个背包、角色装备及其他非目标资产冻结；owner效果之外的变化须在终态发布前中断。模型没有整个world，不能核验这些资产。
4. A3技巧索引与本次C2/已核实技巧槽一致，技巧前像、实际A3经验+1/+2/9999封顶及外层真实技巧投影匹配。codec保留u8/u16域，不把任意skill字节称为已验证技巧索引；未知索引、未知映射或投影不一致不能发布最终confirmed。本任务没有实现技巧投影。
5. 跨请求去重/共享锁、256请求上限、唯一A0发送、异常与恢复、当前UI可操作入口及保存/永久serial核对均属后续接线。纯模型不验证当前配置可信性、真实随机分布、技能存档、数据库提交或崩溃耐久。

## 离线检查与清理边界

测试只复用T287历史67基底，SHA256 b265c024de3b66c9ea844c9e6926876bbaf90fc04ccb71a48566e8ae368a60b9；所有改动后的宠物、BE/A3、费用、profile及包序列明确是synthetic，不能冒称实服合成捕包。

`python3 -B tools/research_pet_synthesis.py`：PASS，22窗口10438B、2 dispatch、T643历史六宠。只验既有归档完整性，未重复四原源全SHA扫描。

专项覆盖成功/失败/删除组合、基础级临界、共同扣级、短税拒绝、完整result0、错误资源槽位/顺序/非目标/属性、BE重复和零费、所有中断前缀、旧epoch/序号、隐藏revision缺口、未应用/伪造transition、非法类型与畸形包原子性，以及冻结public/evidence。

必要源码证据与单测均跟踪，无新增var产物。本子任务交付后停工，等待root验收/集成；里程碑清理须由root确认补丁等价及无独有成果后执行，本任务不删除任何工作树或分支。

最终回归：`PYTHONPATH=tests/unit python3 -B -m unittest test_pet_synthesis_execution test_pet_synthesis test_pet_synthesis_dispatch test_pet_revive_intent test_pet_lifecycle -q`，95 tests / 0.458s，exit0；其中新模型25 tests。未跑全仓默认检查或浏览器/实服。`git diff --cached --check`在交付前通过。

给root接线的收据映射：evidence.result.outcome的random_failure应映射玩家收据顶层outcome=failure；success保持success；短税拒绝为status=rejected/result.outcome=tax_rejected。合并public和evidence前筛除source_effects[*].record与new_pet等完整内部证据，避免向UI重复发送大源对象。技巧字段应称实际A3返回skill/skill_experience；若只保留实际值而没有前像核对，不能称技巧成长/保存已验证。
