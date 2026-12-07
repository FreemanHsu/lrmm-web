# T440 回避术最小可玩差距（只读）

基线41b1f35附近，独立agent只读旧原件及现有代码，无文件/网络/实服/SQL/进程操作；root记录结论，不冒充真实施放验收。

skill1是主动持续效果，不是学习后常驻。T045原client0048ad92–0048ade9自选施放调用0041cbc0，编码0041cc33–0041ccf2的98；server0804d3bb绑定GetSuccessRateByDodge@0804de30。可最小收束self目标，沿当前实体和私有身份；静态targetClass/pkTargetClass为t1110000，server0807c0f7–0807c10b关系0自身绕过距离，其他关系不外推。

原s_SkillData.MYD SHA5d1e9b9d12dd39de495010fcc305ea26f8399567246d8c2ffd408a127dfac9fd，首行offset0 ff01010708000300b80b000088130000：skill1/lv1、7MP、distance8/range0、requireSP3、3000ms持续、5000ms冷却。原客户端skillinfo第一行→spl100.sct，其SHAff7e4fa782d4ded9fb8a0c62002eaeafa1f4bded99ed91d0efd2460925c2fd0c的首行也含7MP/5000ms。这是历史静态表，运行配置必须固定只读查询，不假称当前值。

新增45：kind:u8 entity:u16LE action:u8 count:u8，后count个(skill:u8,effect:u8)，完整长度6+2n；SendStartEffectSkillPacket@08079c40为kind3/action0/count1，ComSkillEffectTime@080b2ca0到期清除并于080b2d5f–080b2dfb发action1；client0040d4c0读取，0040d594–0040d666本人effect槽增删。包没有剩余时间，不能以本地倒计时伪造结束。ApplySkillEffectiveTime@0807acb0、0807ad71–0807ada7记录active/expiry/skill/level/effect。

单目标已知路径MP BD(0807ca02–0807ca27)→99(0807c77b–0807c7d3)→排除本人的9A→45开始(0807c88a–0807c8ce)。最小成功谓词应权威MP+匹配99+45开始，不能沿自疗HP条件；需核固定skill1 property对应此路径。当前skill_session/intent/UI固定6lv5/70MP、无45归约。

下一步只查skill1/lv1实际consumedMp/continuityTime/coolTime和targetClass/pkTargetClass/targetRangeClass/positiveEffect/effectIndex/effectingStat，补45归约与self入口、开始结束及恢复。入图持续状态重建/失效来源仍未知，恢复不得重发98。实际使用和自然到期、原动作特效对照待；不扩宠物/任意目标，不再重做全技能盘点。原件索引沿T045/T418，临时server反汇编是只读展开副本，后续确认时需归档必要脱敏窗口而非依赖/tmp。
