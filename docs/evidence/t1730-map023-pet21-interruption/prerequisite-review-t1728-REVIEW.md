# T1728 — 宠物先升级与MP上限的有限只读核查

结论：当前**正常023六口袋、wounded023_growth**路径未发现“宠先升21/MP上限变化”所必然触发的固定20级或58MP误拒。应继续现3周期/600秒的完整召唤→单次当前目标→真实结算→召回→checkpoint路径；本项不需先改产品或另建驱动。未来21级属性必须取实际B8/BC/67，不能从历史每级+2MP外推。未执行新战斗。

## 1. 当前事实及原机制

本次只读 `var/t1726-growth01/report.json` 最后完整946像：主人20级/XP72439/SP3，下级81751；宠pocket1普通208为20级/XP80269，下级81751，HP182/182、MP58/58；3 attacks/3 settlements，未达主人22/SP5。距宠下级1482XP、主人21级9312XP、主人22阈值102368尚差29929XP；这些只是原值减法，不承诺击杀数/未来奖励。

固定原证 `docs/evidence/t619-pet-growth-source.json` 八个机器码窗口hash已逐字核：原server SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，client SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。未重新反汇编或读取私有配置。

- `0x8092a10..0x8092b89`：B6精确10B，slot0..2+u64当前XP；B8精确50B，slot、u16等级、2保留字节、u64 base/next、14u16完整stats。B8不携当前XP，不是SP/自由点通知。
- `0x8099ba3..0x8099bbb`：自然升级调用 `XBATTLE_HENCH::Refresh()` 后把最大HP/MP拷入当前HP/MP；`0x8099bf9..0x8099c09` 再调用 `SendLevelUpData()/AlarmLevelUp()`。
- 原Windows `0x4091e9..0x409272` 读取完整属性并另把显示MP设max；网页没有照做客户端治疗，而只采用实际包值。
- `gateway/pet_growth.py:9`、`pet_view.py:239`、`pet_lifecycle.py:169`：B8更新当前view等级、两个阈值和完整14stats/HP/maxHP，保留XP待B6、synergy/budget和原origin；不增宠generation。实际BC另按完整31B当前槽更新stats/synergy，无需伪造BC或要求本地补满。

只复用T1019实际原包：actual02/669 16→17 MP50→52，actual06/679 17→18 52→54，actual08/685 18→19 54→56，actual10/692 19→20 56→58；每份实际B8当前MP=maxMP。当前生产PetLifecycle逐原包重放成功，generation/origin保持。另当前完整 `growth_raw_proof` 重放actual692 before_pet_recall的全部原raw/SSE通过。这支持现机制，不是21级数值或新现场保证。

## 2. 当前各门如何处理

| 位置 | 现有行为与边界 |
|---|---|
| `fireball_growth_assets.py:219` / `fireball_growth_once.py:58` | 023初始普通208要求真实level>=20，未固定20。主人只20/SP3或21/SP4。宠MP要求 `stats[11]==stats[13]`，未固定58。wounded模式仍严格高于当前maxHP一半，主人满HP。 |
| `test_pet_leaf_collection_live.py:95,936` | B8完整14stats/等级/base/next进入逐字段宠ledger；BC/BD按实际完整字段/单字段更新。当前raw/SSE必须同序精确重放，非源宠不许混改。 |
| `fireball_growth_assets.py:184,408` | 正宠B6必须真实增长且同一resource/generation；B8不替代B6。结算绑定实际同目标death/hit/owner+pet rewards。原健康史先受伤/曾≤半血或死亡仍停止，升级回满不能抹掉历史。 |
| `gateway/pet_recall.py:25` / `GrowthAssets._pet` | 53→8E→原新67对照**当前**已升级view的level/XP/base/next/14stats，不要求仍等旧20级origin。新67错MP/XP等仍conflict。 |
| `GrowthAssets.from_checkpoint:241` | 先重证上一完整正结算/召回；普通208 level>=20；当前MP==当前maxMP，wounded flag继承，不重置600秒，不造fresh66。合法升级后若实际MP仍未满，root轮间门正常停；没有理由放松。 |
| `fireball_growth_motion_ledger.py` | 普通六口袋及checkpoint按真实life/代次/seed/HTTP证明，无MP58或level20锁。B8不会自己新增移动/换generation。 |
| `GrowthBudget.reserve_attack:218` | 主人20/21及SP匹配、当前208代次、主人满HP和宠高于半血；不限制宠level20/MP58。每次须前轮已结算，最多3次/600s。 |
| `threshold_proof:148` | 只处理原主人B8→46(+1SP)→B6，20→21 base81751/next102368，再21→22，22/SP5设置reached。宠升级不增加主人SP。到达后root先正常召回再停，不应调用下一checkpoint。 |

仍有限制：专用 `prepared_active`/`recall_only`入口明确固定旧20级/HP182/MP58（ledger:30，assets:217/222，flow:54/66）。未来若21级时发生未决/未召回中断，不能直接复用该旧入口；应保留完整失败/原包并按最新前像另审。正常完整召回后的六口袋路径无需走这些入口。

T1705面板准备后更新源及原dispatch完整比较保持：若B8/BC/自然BD恰在冻结expected_source之后到达，可以正常保守拒绝未发送请求；无自动重试。这与“稳定已升级状态被硬编码拒绝”不同，不能以本审查授权吞竞态或改生命。

## 3. 现有窄测试与尚未声称的覆盖

- `tests/unit/test_pet_growth.py`：精确B6/B8长度/槽/保留字、完整stats与非补满MP、origin不变、同代/原子坏包、升级后召回及错XP拒绝；生产dispatcher只更新当前宠，主人/运动隔离。
- `test_slot2_growth_live_driver.py:196,240`：B8全投影/保留字与错budget反例；旧actual226 B8在hit前的真实结算顺序。
- `test_fireball_prerequisite_growth.py:82`：真实decoder的**合成主人**21/22、SP/阈值/旧技能和600秒/3次/未知毒化，不是宠21实测。
- `test_fireball_growth_checkpoint.py`、`test_fireball_growth_wounded_scope.py`：完整真实召回checkpoint、原prefix/时界/owner与MP边界；T1724另有两checkpoint完整模块组合。
- 本项 `check.py/check01.log/findings.json`：只实际历史B8/原窗口与当前946scope核查，未生成猜测21级stats、合成奖励或跑全套。**尚无当前三周期driver中“宠20→21后同会话再次summon”的实际验收；不能将本有限源码检查称该实际已经完成。**

## 4. 最短继续路径

1. root用已核946完整前像/实际计时重新建立普通023六口袋entry；当前source和197目标重新取，不复用旧怪。沿现wounded模式、每次完整recall checkpoint、全局3attack/600s继续。预计的升级不能替代实际B8/B6/原67。
2. 若宠先21且全部原包/资产/当前MP满，现门可继续同会话；若未知、健康史触线、MP不足、时间/批次数用完，则正常停止保留完整当前记录，不能追击未结算或反复重发。
3. 主人实际达到22/SP5（两次真实主人B8+46）后停止成长预算，保留六口袋。技能8已学0/allocated0，不重学。复用现 `SkillAllocationIntent/skill_allocation_session` 与正常I面板，精确一次+5（`skill_allocation_profiles.py:17`首阈值5），以实际47/46及完整资产确认。
4. 再用已有 `test_fireball_live.fireball_mode(level=1)` / `fireball_current_profile(...level=1)` /正常确认段：当前真实8lv1、主人MP>=15、可信 `fireball_profiles.profile(1)`（15MP/5500ms/monster/distance8）、当前目标。继续按原MP/99/45及完整资产守卫，不重施其它已验技能或沿旧固定怪。

没有发现要求在下一正常批次前先改成长level/MP接口的确定缺陷；建议不另实现“宠21模式”。需要的只有观察实际升级并保留当前既有停止边界。
