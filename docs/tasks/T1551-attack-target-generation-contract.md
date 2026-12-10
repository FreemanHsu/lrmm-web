# T1551 普通攻击目标身份

基线98891f85；T1546/T1547确认多成员攻击正常入口和主人先/宠槽0..2逐7A已存在，本批不冒称新增组合协议。新增目标身份校验是实际组合验收前置。

/api/attack保留epoch/target/actor与宠generation，增加必填expected_target精确{resource,entry_generation}；调用者必须提供当前所选怪物身份，不由服务端给缺字段补当前实体。原7A不改变。网页在第一次请求前冻结本次目标，所有成员使用同一身份；每次HTTP前后仍核当前选择revision及成员/目标。服务器request_lock内先核该对象与当前key一致；发送的真实socket write gate再核捕获key/id/resource/entry_generation及存活。换代/移除/死亡停止后续，不重发、不回滚已发送成员。

T1551候选后端/Python窄测；root前端、现有使用者迁移与集成。旧缺字段调用应明确拒绝；原历史报告和包不改。真实原协议动作与客户端等待/组合原子性不可混称；网页顺序停止是有界适配，不承诺所有成员都能击中同一已死怪。

T1562根审补充：写入前要求目标存活；写入后同身份的真实正常死亡只结束本次参与，不作为旧目标强制恢复，也不得重新置combat.target或发送attack_requested。真正换代/移除以及原宠代次过期保持旧保守恢复，绝不补发。共享send_motion_action的可选after_guard默认不改变其他动作。原T1555对写后死亡保守重连的有限接受由本条覆盖，原报告保留。

## 本批验证

T1551目标门17组、T1562写后6组及root相关603项通过；正常页面全部成员使用同一冻结目标身份。原默认01十三个旧请求形状失败与02两个旧JS目标夹具失败按真实阶段保留，T1560/63及root仅补合法身份，原断言不改。Python默认8874项/7skip已OK，JS/地图/缓存画布分段完成，未称整条默认脚本exit0。详[根验收](../evidence/t1550-summon-drag-and-attack-target/ROOT-ACCEPTANCE.md)。没有新实服组合攻击。
