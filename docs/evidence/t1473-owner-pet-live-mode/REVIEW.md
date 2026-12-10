# T1473 · 既有 self-family 的主人→宠物窄模式候选

仅 `var/t1473`，未改公共文件、没有提交、无浏览器/网络/游戏/SQL/VM/服务动作。`owner_pet_positive_mode.patch` 仅在既有 `tests/browser/test_self_effect_family_live.py` 最后CLI分派之前追加定义；全部旧函数/类及默认/旧single7入口保持。`owner_pet_positive_mode.py` 是待插入片段，无main，不提供默认live命令。

## 固定接口与职责

`run_owner_pet_positive(x, raw, *, assets)`：root已经正常选择并认证/adopt slot0；强制第三方完整资产守卫，不提供默认。缺守卫在触碰页面或写入前拒绝。只操作现正常I区块：活动槽字符串`0`→预览→取消→重新预览→一次确认→实际双证→最后完整资产检查，返回final给root。root已确认DOM `#owner-pet-positive-target` 的value为`'0'`。

模式不登录、不移动、不购入、不召唤、不学习/分点、不reload/resync、不调用close，不等待宠45。新root外壳决定是否在返回后做一次完成态恢复，并负责异常cleanup、正常退出、最后尾包/源码/lease审计；候选绝不标整个run passed。内部180秒只限制这段调用，不把历史离线时间或生命回退变成容差。

- `assets.observe(state, rows, requests=...)` 返回dict，至少 `epoch`真整数等当前epoch，`full_assets_verified is True`；其实现必须真正重放完整资产，不能用恒真替身。
- `assets.cast_proof(before, after, body, rows)` 返回 `{before,after,body,receipt,raw}`；本候选的 `owner_pet_positive_proof` 独立重算，同整份JSON相等才将 `assets.cast=proof`，随后再observe。before/after都是传入实际快照；root如果另有dispatch前像，必须另算那一份，不强行与driver桥时钟相等。
- `x.report.raw_offset` 必须root在本次完整entry前冻结；复用现 `single7_rows` 32MiB完整NDJSON界。所有实际post前缀严格login/select/唯一owner-pet-positive，root可在关闭后调用 `owner_pet_positive_http_budget(...,final=True)` 核4POST。
- fresh快照标签 `owner_pet_positive_fresh`；其它为 `owner_pet_positive_cancelled`、`owner_pet_positive_before_cast`、`owner_pet_positive_result_candidate`、`owner_pet_positive_before_root_close`。result candidate先snapshot留存再校验。root不能把这个标签本身当认证已成立。
- `OWNER_PET_POSITIVE_EXTRA`只列新增模式直接依赖；root仍须合并原driver源闭包、实际guard/helper、历史桥、执行外壳及其真实来源，不是完整deployment清单。

## 可直接复用与不能直接套用

固定selector：完整057/arlen/type0、唯一已学2/7/60、精确当前能力、八宠/三个既有active、active0资源543/200、严格origin/current stats、同generation有效静止位置、切比雪夫≤8。不要求满HP，不把现有宠变成新召唤，不以历史866授权当前发送。

raw proof复用生产 `OwnerPetPositive`、`skill_alarm`、既有完整33B `haste_bc` 与 `counter_learning_assets.prefix`。按实际快照时界截取，局部ordinal明确叫replay_sequence，绝不冒充gateway RXsequence。唯一匹配99+相邻主人60MP；自然HP/MP只能真实包向上，非vital/points/budget不变。成功仅result_observed/effect_observed=false；当前完整收据必须吻合。该函数**不是**全八宠/库存/计时守卫。

旧 `test_pet_heal_live.protected_assets` 通配删active HPMP、`choose`要求满HP且硬编码6/70，不可当本操作完整资产保护。旧 `existing_proofs` 强制target3与45也不可套。T1444 `CompletedSevenAssets` 固定slot2六口袋/已完成7；其前缀单调、旧段尾包重放、严格request/resync与正常收尾思路可复用，不能实例化后改角色字段。

T1436 `historical_fresh` 已严格绑定真实866完整前像及两条尾BD、582源、原68/九timer/八宠、原口袋派生budget桥；其独立真实UTC/mono窗口和HPMP债务保留适合root fresh前件。它仍要求root证明没有中间slot0会话，历史pins/依赖不能当新部署证明。T1438是未执行的native W1零业务壳，900秒A/B/收回合同与本次强击无关；不能借它的未执行状态、旧offline或native权限作为本次授权。

## 准备完成与明确未完成

`check.py` / `check01.log` 10项首轮通过：真实866只作历史selector例（新增能力为明确synthetic）；纯生产模型双序合成成功；相邻自然MP；缺/错/重复99与错误二次扣费；非vital/owner预算/旧epoch/换宠/未来包拒绝；假终态/多字段body拒绝；固定请求前缀；缺guard零触碰；全部旧定义AST不变且无新增CLI、登录/关闭/恢复。没有运行浏览器或用mock守卫宣称整链通过。无检查失败，首轮日志保留。

root尚需实现并独审本次完整same-entry守卫：真实PetLifecycle逐包、所有非源宠/owner/库存九timer/技能/GP/SP/44/任务/XP/原始记录等；对主人唯一60MP许可，宠物生命变化必须真实自然包解释，未知变化停止。历史866→fresh生命债/时间界、最新T1464部署、独占租约、自动恢复cleanup-only、是否一次completed恢复、最后正常close和捕获尾也均未由本候选解决。**不能因为这10项通过就实际调用。**

已将完整依赖签名报root并获认可；候选完成停止，待root主审接线。源SHA见source-sha256.json，产物SHA见manifest.json。
