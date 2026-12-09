# T900 · 自有宠20lv2纯模型与固定编码

目标：实现T899正常宠物技能流程的纯协议/意图底层；不是独立功能交付。root拥有公共接线/状态/实际操作。共同基线为本任务提交；原证T894已根复跑，当前配置29列evidence/t899-pet20-config-01.json一致。必读research/t894-pet-skill-entry.md、gateway/skill_cast.py、fireball_intent.py、pet_heal_intent.py（如存在）、T899任务。不得继续全量研究或改其他技能。

只修改新gateway/pet_target_skill.py、新tests/unit/test_pet_target_skill.py及本记录。独立worktree由root提供。无网络/API/SQL/Chrome/配置/共享缓存/原资料写入。复用skill_alarm严格99解析，不读99 value为伤害；无客户端HP/MP预扣，不执行I/O。

冻结接口：profile(caster)→独立字典或None，caster严格{slot,generation,resource,level}，slot0..2、generation正安全整数、resource269/208、level16，全部不接受bool。返回{profile_id:'own-pet20-level2-v1',skill:20,level:2,resource,pet_generation:generation,pet_level:16,mp_cost:10,max_distance:8,cooldown_ms:5000,target:'monster'}。pet_target_request(slot,monster_id)仅98 slot14hex 04 idLE2 +5零字节（与现有kind4编码相同的忽略尾规范化，不声称原Windows尾为零），固定skill20，无HTTP任意skill/tail。

PetTargetCast(request_id,caster,target,before_mp,barrier)：target严格{kind:4,id:0..1023,generation:正safe,resource:1..65535}，caster上述shape，before_mp10..65535/barrier非负safe；全部clone。public()精确{kind:'pet_target',request_id,skill:20,level:2,caster,target,expected:{mp:before_mp,cost:10},status:'pending'|'confirmed'|'failed'|'resisted'|'rejected'|'unconfirmed',mp_observed:bool,result_observed:bool,raw_result:null|u8}。epoch/timing在session；不含伤害或effect期限。

observe_stats(slot,values,seq)其中values为稀疏0..13:u16实际原BC/BD已解析字典；仅该slot的相邻MP减少10可置mp_observed，自然回复更新baseline，主人/其它宠不能补证。observe_alarm(parsed99,seq)接skill_alarm返回严格五字段，仅caster/skill20/kind4/id匹配；其他有效消息可推进seq但不归属。seq严格单调，旧seq不倒填，畸形新输入原子失败；终态不升级。

result1+该宠MP双证→confirmed；14+MP双证→resisted；0无MP→failed（若已见扣MP则unconfirmed）；2/4/6/9无MP→rejected（若已见扣MP则unconfirmed）；其余匹配码unconfirmed。0/14以及其他结果的CD由session依据发送时间/原规则维护，不用value推断。finish()只能未决变unconfirmed，不伪成功；重复99不覆盖first raw，不同匹配结果若仍pending则unconfirmed。无法排除自动战斗、目标/宠代际变化由host调用finish，模型不自称已验证归属。

有意义测试：槽位/目标范围bool/完整字段/clone；固定11B各槽；结果与MP两序、自然回复、错误宠/主人、0/14/拒绝/未知值、旧水位/重复/畸形原子、终态冻结。全部离线，可用root.venv，不要求生成资源。完成提交+测试结果+边界，停止待root验收。后续session/UI由root协调，不能把本模块标为玩家功能完成。
