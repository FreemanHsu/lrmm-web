# T1496 下一新增玩家操作有限筛选

**推荐：主人遮蔽术7/lv5 → 自己既有活动宠（首代表543）。** 新增的是已学主人技能的宠物目标入口；不是重放主人自用7、学习/分点，亦不重施已完成2→宠。所需普通资产和现有可信配置已有证据；仍须root冻结新接口、实现后fresh准入，不能把本报告当登录或发送许可。备用只保留一个：控制组双成员联合普攻，暂不优先。

T1465两原候选已被后续完成：主人2→宠已有880实际双证及后续独立恢复；057首轮BGM按root本轮指令已集成测试，FEATURES/CURRENT的“构建中”文字是未更新索引，不再列为新增候选。活动宠生命/主人MP恢复欠项独立保留，不占本次唯一主线；第二账号待答不再询问。

## 推荐项的现有依赖

- T692 原完整property/data与消费窗口归档 `docs/evidence/t692-skill-family.json`：7的effectIndex是5，positiveEffect1、targetRangeClass0、effectingStat0；normal与PK均`t1111110`，主人→同owner活动宠关系2位为1。关系本身以T709/T1466 GetBattleRelation证据为准，不能把self配置直接当任意目标权限。
- `docs/evidence/t697-current-config-02.json` SHA **802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb** 已是现 `gateway/self_effect_profiles.py:6–12` 使用的可信配置。纯核唯一7lv5完整33列：50MP、最大距离8、range0、requireSP50、duration6500、CD7000、effect5、两mask完整及两个唯一count=1。没有重新SQL，不冒称当前进程内存另核。root可按既有provider来源策略复用该精确行；不需要为了筛选先加一次新查询。
- `var/t1477-cast01/report.json` 的真实880 `actual_dispatch_before` 完整4A有 **7/lv5/累计50SP**，主人MP915；同次已有活动0/543、活动1/2035、活动2/2034。这证明无需普通取得材料、学习、加点或重召即可得到样本前件，不证明下一fresh仍满足。当前索引最新885/886已完成零业务恢复，下一前像须绑定其root封存完整末态及真实尾，不可拿880旧生命直接发送。
- T692既有原程序窗确认1/2/3/7无单独即时伤害/恢复覆写，默认量归零，effect5走普通持续槽；T1466 `var/t1466/source-evidence.json`/REVIEW 的 `ApplySkillEffectiveTime 0807acf1–0807adbf` 是宠分支内存槽/expiry比较，`0807c88a–0807c8d5`只有target kind3才发该路径开始45。这些窗口可直接做7候选的有限复核，无须全族反汇编或扩PK。

**结果界限必须沿2→宠：** 仅当前主人相邻恰扣50MP与本次matching99(1)形成`result_observed`，`effect_observed=false`。7的6500ms只是配置来源，不是可见宠倒计时/结束保证；不要求宠45或BC、不拿self7三证或pet18→主人45补证。目标是否实际减伤、当前effect槽、覆盖/自然结束/保存仍未知。本次不安排战斗来伪证收益。

## 产品缺口、最小复用与归属建议

当前代码明确只固定2/lv7：`owner_pet_positive_intent.py:12,22,39,67`的PROFILE、98 skill字节、MP门与public；`owner_pet_positive_session.py:31–37,72,95,165,236`可信配置/已学检查/CD；`client.py:480`私有sender；`standalone.py:266–273`provider；`web/owner-pet-positive-ui.js:8–9`唯一profile校验。当前正常页面不能发送7→宠，不能只换一个标题。

建议root下一合同只冻结两个精确组合，原2默认和原收据逐字保持：

1. **纯模型/codec**：在既有owner_pet_positive模块增加封闭7lv5 profile，原2作为默认兼容；请求skill只能由可信组合选定2或7，不开放任意skill/raw。保持同六字段target和统一RX水位，MP50/99skill7精确归属，所有异常沿既有unconfirmed/conflict。
2. **会话/公共接点**：仍同 `/api/skill/owner-pet-positive`，已有expected.skill/level/mp可表达新组合。真实4A、owner身份与目标完整代次/生命/位置/8格、最后write重核、共享请求ID/owner CD及业务锁全复用。capability需要能公布两个精确组合；建议保留旧单能力形状兼容并另公布有界双能力集合，最终命名由root冻结。不能在第二会话另造锁或改自用入口。
3. **正常I组件**：现OwnerPetPositiveUI增加两技能的明确选择、50MP预览/取消/唯一确认；旧2与快捷栏2自用不变，7自用入口不变。result文字仅回复/主人耗MP/宠当前效果未证；不播放self7动画。
4. **有限实际流程**：扩现 `tests/browser/test_self_effect_family_live.py` 已有owner→pet模式及其原资产helper显式skill/profile，保留2旧模式，不建新CLI/登录栈。root拥有公共client/standalone接线、源冻结、租约、完整资产前像及正常退出。

候选普通样本：slot0在057，fresh当前已学7lv5、MP≥50、主人及目标静止/存活/同owner、目标合法资源且≤8格、完整八宠/库存/九timer/任务/技能/GP/XP/SP与已审前像衔接。优先现有活动0/543，**零移动/零购物/零召唤/零学习/零分点**；预览取消0POST后唯一7请求，观察原包、同entry硬刷新0POST、正常收尾。若首目标不满足fresh位置/生命/锁等，不自动换目标或增加setup。完成态恢复作为root单独有界后段，原MP/活动宠生命债不因新操作局部相符而关闭；不循环施放获取成功或等待猜测的效果结束。

## 备用：自定义两成员控制组的联合普攻

原T1027合同已证8组slot模板和控制选择；`MemberSelectionUI.selectGroup/storeGroup/toggle`已在正常页面，`GameplayUI.attack()`（119–138行）按同一个selection与revision逐个请求主人→所选宠物，使用既有 `/api/attack` / 7A；每次请求前后核当前目标/成员代次。T1030合成子集攻击测试已存在，T1033真实组5只验移动，FEATURES仍明确组合攻击欠项。此候选无需新协议、第二账号或新学习。

但当前slot0高等级成员可首击杀死普通怪；代码会在目标死亡后取消剩余成员，**一场普通真实样本不保证两名成员都派发或命中**。还涉及接近/动态目标、非原子多请求、主动反击、XP/掉落/生命全资产变化，不能为补第二条请求复活目标或重复抽样。因此不优先于已有静止宠目标/MP-only的7入口。若以后推进，先冻结有界一次组攻击意图/允许部分实际派发的验证合同；不把“两个HTTP”当两个实际命中，也不造共同ACK。

## 本轮验证

只执行 `python3 -B var/t1496/check.py`：T697完整SHA、唯一7lv5全33列、现可信profile、两mask关系2位、真实880完整已学与既有543六项纯检查通过。`evidence.json`含所读来源SHA、历史选择依据与未知项；`sha256.json`固定交付产物。无产品修改、实服/网络/SQL/浏览器/VM/进程管理或新原版资源研究，无提交。此为下一合同选择，不是新增入口已实现或真实成功。完成停止。
