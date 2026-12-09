# T933 · 已学23lv3施毒术的有限机制契约

基线 `f90394d7`，2026-12-09。**实际已学施毒术是23lv3，不是9。原23不允许普通怪物、本人或自有宠目标，不能按现有火球怪物入口立即开放。** 23的下一实施前件是合法第二自有会话、原PK区域/关系及可信目标身份。root已要求把这些前件纳入多人队列；不等账号、不继续寻找全技能替代品。本任务仅离线研究，未实现产品、未查当前SQL、未登录或施放。

## 纠错证据与精确静态profile

T928 actual02 `report.json` 的 `steps[2/11/12].state.world.skills` 分别为fresh_entry535、relogged539、final_assets539；三个完整18项列表均含23lv3/SP75、24lv3/SP75，**无9或10**。这不是从能力目录推断已学，也不是当前连接权限。新施放仍需fresh完整4A。

原 `skillinfo.sct` 与原MYD名称一致：9“虚弱术”（减弱攻击力）、10“束缚术”（减弱攻击速度）、23“施毒术”、24“火毒术”。任务最初9/10毒术编号有误，root确认后仅将同一T933更正为23，未新增学习/升级。旧T734已指出9名称及未学问题，本次复用其结论，不深挖9实现。

|字段|23/lv3：本次目标|24/lv3：仅有证差别|
|---|---|---|
|consumedMp / maxTargetDistance / targetRange|80 / 8 / 0|80 / 8 / 0|
|requireSP / continuityTime / coolTime|75 / 12000 / 8000ms|75 / 10500 / 8000ms|
|targetClass / pkTargetClass|`t0000000` / `t0001110`|相同|
|targetRangeClass / positiveEffect|0 / 0|0 / 0|
|effectIndex / effectingStat / maxLevel|8 / 0 / 3|9 / 0 / 3|
|原Data offset / Property offset|1936 / 996|1984 / 1040|
|Data长度 / Property长度|16 / 44 bytes|16 / 44 bytes|
|原等级脚本 / 主资源 / 创建音|spl242 / ef251 / 0232.wav|spl252 / ef252 / 0233.wav|

75是等级累计SP门槛，不是施放扣SP。profile是原静态候选，不是现部署已核能力。源端持续时间还可能受目标效果修正；12000只作名义配置，不当实际倒计时或固定8跳承诺。

保留下一任务线索但不开放：9lv3 Data784为60MP/8格/range0/SP25/6500ms/CD7000，Property352为effect6/stat10/max5、普通mask`t0000001`/PKmask`t0001111`；10lv3 Data864同数值，Property396 effect7/stat10/max5、同mask。两者未学，不能把这些静态候选当作可直接施放的能力。

## 目标关系是硬前件

原loader `08083b45–08083bb5` 把字段2（普通mask，去掉t）存入property+0x1f，`08083cf3–08083d4b` 把字段3（PKmask）存入+0x17。`CallSkill@0807c02d–0807c17c` 先调用CheckPKAble；允许PK时取+0x17，否则 `0807cff5` 取+0x1f，再按GetBattleRelation返回索引检查，0位直接返回result5，早于CD/MP。

`GetBattleRelation@08079d90–08079efb`：同种同id关系0；同owner自身角色/另一自宠关系1/2；其它角色关系依队伍/公会/阵营等为3/4/5；任一怪物关系6。23只有PKmask索引3/4/5为1，普通mask全0。因此：

- 现怪物kind4入口不能开放23，不能改mask、传其他kind或绕过射线/区域来试。
- 本人/自有宠关系0..2不是安全替代目标，即使同图也不允许。
- 第二自有账号只是必要条件，还须原PK条件和有效目标关系；同账号历史另一角色不构成双会话。
- `0807cfd1` 的map71特判先要求targetRangeClass非0；23为0，不走该区域技能例外。不能以该分支扩大单体23。

当前部署目标mask和实际区域PK资格未核。缺前件只阻塞23，不阻塞T931地图演员和其它已有机制的交付。正常I面板可继续显示服务器已学23；不得把“已学”显示成“可对当前怪物使用”。

## 请求与权威结果

原客户端实体目标sender `0041cbc0–0041cd35`，服务端handler `080dfee0–080e00b5`。角色23单体对另一角色的形式为：

```text
98 03 17 03 <targetEntity:u16LE> <targetOwner:u32LE> <targetCharacterSlot:u8>
```

共11B，23十六进制17，不带level/坐标/持续时间。非kind4目标必须通过CheckClientInfo，**尾5B是目标的可信私有身份，不是本人的身份，也不能复用怪物零尾**。发送者只能来自已鉴权会话；公开HTTP不能接收raw、目标账号ID或私有槽。本文仅给布局，未生成或发送含真实身份的fixture。

复用既有角色技能前置：完整已学等级、存活/施放允许、MP≥80、共同CD、目标当前同图、距离Chebyshev≤8、射线/目标/关系检查；首批静止、唯一pending、当前epoch及entry_generation仍是网页归属限制。不得给23建立独立于4/8/11等的角色CD。既有2/4/6/9前置码、3/5/7/8目标/距离/地图类结果沿T722/T773共用路径，不把5仅叫“射程不足”。

23的成功函数表槽+0xb8明确指向`0804df80`（基础100）；共同`0804e650`仍执行随机与修正，不能承诺总成功。23没有即时伤害/治疗函数覆盖，默认负值归零；本次伤害机制在effect8周期，**不把99尾解释为毒伤害**。随机0早于MP扣费但已写共享CD；14抵挡走扣MP及99/9A，不能叫免费拒绝。无匹配/未知/断线保留未确认，不自动重试。

单体成功/抵挡主路径 `0807c65e–0807c8d5`：本人MP stat11更新 → 本人99 → 排除caster的9A；目标为kind3且效果设置返回true时，另向**目标本人连接**发送开始45。没有95区域结果。关键分工：

|通道|能证明什么|不能证明什么|
|---|---|---|
|caster相邻MP BD stat11下降80 + matching99(1,skill23,kind3,target)|本次施放处理成功、扣费已观察|不能单凭caster收据宣称目标效果实际覆盖/刷新|
|目标9A（含caster实体、目标、23/level3）|目标侧收到这次技能广播|不能替代caster99或MP；尾不当伤害|
|目标45 action0 `{skill:23,effect:8}`|目标本连接效果槽开始/替换已观察|无caster/level，必须与唯一手动意图/两边时间及实体归属结合|
|目标BD `03 0a currentHP:u16LE`|服务器当前绝对HP|不携带skill/caster，不单独归因23；caster不能猜目标HP|
|目标45 action1包含23/8|效果结束已观察|不撤销已完成施放收据、不代表退款|
|目标新66完整效果尾|恢复时当前效果槽状态|不能补旧99/MP/45开始确认|

99严格8B/9A严格11B继续复用现codec，但99的目标只有10位，首批目标entity仍须≤1023且不可截断。目标完整私有身份的可信来源、远端entity生命周期、两自有会话间的证据关联接口是**尚未实现的前件**；不能把当前仅本人的 `_self_heal_identity` 改成万能target provider。

## 周期、覆盖与结束

`ApplySkillEffectiveTime@0807acb0–0807ae68` 以effect槽存active、skill号、expiry、effect数值和等级。若原expiry比候选expiry更晚，返回false，不刷新；99成功仍可能出现。所以caster收据须与目标效果观察分开，不能从99构建完整目标active表。

23/24的effect公式分别在`0804e290/0804e2b0`，只用等级和原float常量：23为level×约0.01+约0.04（lv3约0.07），24为level×约0.005+约0.025（lv3约0.04）。这里只记录源实现，不把公式放进网页预测HP。

目标主人 `XHERO::DotEffect@080ad130–080ad310`：effect8 active位+0x189dc、值+0x189e4；读取目标maxHP字段+0x6a，浮点乘后按原指令转换，再与当前HP比较。非死亡分支调用SetAsyncSTS(10,新绝对HP)；死亡走Dead，已有HP/死亡恢复协议处理。每次后写下一周期为当前服务器tick+0x5dc，即1500ms。触发条件为nextTick<now；它不是按caster99时间精确每1.5秒扣一次。原`Com@080b839e`先处理到期45再DotEffect，因此不能在expiry边界额外自行补跳。首次相位、实际tick间隔/次数、自然回血混入、断线保存均未实测，不承诺固定总伤害。

目标宠物也有`XBATTLE_HENCH::DotEffect@08096510–08096744`、独立effect8/9、1500ms、LimitWord/绝对stat10/Dead分支；仅作为原机制差别归档，不开放其他玩家宠物目标或宣称与主人精确数值舍入相同。未发现可供本任务使用的怪物DotEffect入口，且mask已明确禁止怪物；不把“未搜索到”提升为全服务端不存在的证明。

主人expiry `080b2ca0–080b2e98`扫描16槽，到期清槽并给目标自身45结束、向周围广播。现`skill_effects.py`已支持raw23/effect8、同槽替换及66完整恢复，可直接在目标自身连接复用；远端9A只提示成功，不能伪造45开始、完整snapshot或本地到期。结束先于迟MP确认时不能重新打开已结束状态。

## 最小实施面与正常反馈

1. **先多人基础前件**：第二自有账号真实双连接/可见移动/离开同步，建立可信远端目标实体代际及非公开身份记录；按已核原规则证明该区域可PK。没有这些，不建立可发送23的怪物端点。
2. 新增固定`23/lv3 → 当前已确认另一自有角色`的窄profile/codec/sender；可复用共享skill_intent/request_id/request_lock/CD、`FireballSession`的epoch/写屏障/当前目标归属、现纯MP观察器和通用99。不用Fireball damage投影，不扩大8专用capture尾许可。目标只由服务端已验证registry句柄解析，不接受用户填目标私有身份。
3. caster公开收据可沿目标技能模型区分`cast_confirmed`（99+80MP）与独立`target_effect_observed`，目标开始欠证不能显示“已持续扣血”。现`MonsterSkillObservations`是kind4/skill4专用，不可套用；目标本人继续`SelfSkillEffects`、原HP/死亡投影。跨会话审计可以关联两边真实原包，不能由一个客户端凭旧HP合成对方毒伤数。
4. 正常I面板从地图选择可信另一自有角色 → 施毒术3级/80MP/名义12秒预览 → 取消或唯一确认；快捷栏仅预览。反馈分列提交/权威处理结果/目标效果与HP观察。收起不撤销，未决仅同步，不重复施放。
5. 原client `41b028+(23−2)`、24同样selector9，指针表`41affc+9×4 → 41aed8`，共用正常表现入口；skillinfo按等级映射spl242/252。原effect资源/音及槽元数据已归档，不借火球ef021或宠19动画。完整INA/动作/混色/图标像素和Windows对照另排，不阻塞将来的权威文字反馈，也不能声称本任务已还原表现。

最小纯离线检查应覆盖：错误9编号/能力目录冒充已学、普通或PKmask不能泛化成怪物、本人与自宠拒绝、目标身份不可从HTTP注入、换代零写入、共享pending/CD、MP自然增长后相邻80扣费、99尾不外泄/不扣HP、目标45开始和结束顺序、caster完成与目标欠证分离、66恢复不补旧ACK、取消零98。当前提交仅验证研究事实和漂移门禁；以上生产流程测试待实施，不冒充已通过。

## root部署待核与有限单次实服步骤

现库核验沿已有20列查询：Data键23/lv3、Property键23、两个唯一COUNT；mask长度8和BINARY精确匹配` t0000000 / t0001110`（实际字符串无前导空格），NULL一律−1，LIMIT2且只接受一行。按T726字段顺序预期：

```json
[23,3,80,8,0,75,12000,8000,23,0,0,8,0,3,8,1,8,1,1,1]
```

同时确认已核版本与实际区域PK资格、可信目标身份/代际和第二会话所有权。读取SQL不等同运行内存；漂移只关闭本能力，不修改原表/规则或把当前9替代23。本任务不执行查询。

所有前件具备后才由root：

1. 双自有连接fresh4A/66/68、各自完整资产/HPMP/效果槽、原地图与目标身份；目标8槽空闲、无其他自动战斗/毒或回血物品污染，目标足够存活；不接触无关玩家。
2. 正常预览取消一次，证明zero98；再次明确单次施放23，唯一98，双方原包/权威投影同步保留。80MP+99作为caster处理证据，目标9A/45开始及随后绝对HP变化作为独立机制证据，不自动循环追成功。
3. 仅有界观察名义持续时间加小余量内实际周期/45结束；每次HP变化记录实际前后值和其它原事件，不反算成99伤害。实际0/14/拒绝按原事实留存；无结果则未确认并恢复，不再发第二次。
4. 正常刷新/连接恢复与退出/重登核两边当前效果、HPMP及完整受保护资产。完成后恢复不能代替未决断线切点；随机失败、拒绝、覆盖更长旧expiry、首次周期相位、死亡与未决恢复保留欠项。

## 可复现材料与边界

`tools/research_owner_poison.py`复用T894完整13字段Property解码器及T045原ext只读工具，四精确Data/Property行、三SCT、25有限机器码窗口和三份最小已学列表投影保存于`tests/fixtures/owner_poison_contract.json`（无认证信息、无真实98）。历史完整report和既有解码器各有引用SHA，不复制账户信息或完整私有快照。源pin：

- client PE `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`
- server ELF `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`
- client asm `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`
- server asm `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`

默认archive核验：`python3 -B tools/research_owner_poison.py`。原件复现：

```sh
python3 -B tools/research_owner_poison.py --sources \
  --source-dir /Users/jun/Repos/lrmm-web/var/research-sources
```

默认client/asm取既有持久原路径；root-image默认`/Users/jun/Documents/lrmm/server-test/run/root-read.raw`，均支持显式路径。默认模式明确不声称重新认证原件；`--sources`先核四原件完整SHA、四表SHA，再逐VA读取，输出应与fixture逐字相同。无需/tmp原件，不写原资料或主cache。

尚未验证：当前配置、任何真实23施放/随机结果/HP周期/恢复、双会话/目标私有身份前件、PK区域合法性、完整原视觉。足以排定实施依赖后停止，不以欠项扩大研究或阻塞现有地图交付。
