# T053 · 固定技能 6/lv5 自疗确认边界

2026-12-06；研究基线 `a40d11c`，工作树另有主 agent 的技能被动集成。只读本地同 SHA 的原 1707 PE、ZoneServer ELF/反汇编、离线 ext 的四个技能静态文件，以及当前 gateway 源码。未发网络/SQL、未登录/施放/消费、未触网关与角色资产。只交付本报告、`tools/research_selfheal_confirmation.py`、T053 任务单；待主审，未提交。

**正常成功的角色 6→自己在此二进制中依次调用发送 `BD 03 0A HP`、`BD 03 0B MP`、`99 result=1`。满 HP 也走同值 HP 更新；9A 广播排除施放者，不得等待本连接的 own 9A。** 这是静态调用路径，不是本轮真实收包证据。T045 的“99+HP+MP”候选没有因满 HP 而需要删除 HP 条件，但其“真实顺序未知”现已补上静态顺序，真实运行样本仍待主 agent。

## 字段与当前实现核查

|项目|精确边界|
|---|---|
|自身属性增量|严格 **5B**：`BD 03 index:u8 value:u16LE`。没有实体 ID，也没有事务 ID。kind3 表示本连接角色。7B 不是合法 BD03 扩展|
|index10|当前 HP；`SetAsyncSTS` 写 hero+0x52+2×10，即 +0x66，并按 +0x6A（index12/maxHP）封顶|
|index11|当前 MP；写 +0x68，并按 +0x6C（index13/maxMP）封顶|
|index13|最大 MP，不是当前 MP、恢复量或冷却。BC03 的 14×u16 数组沿同一序号|
|99|8B；`packed=(caster<<13)|(target_kind<<10)|target_id`，result u8、skill u16、value u16。自疗匹配 caster3/target3/当前裸 ID/skill6；没有源实体 ID|
|9A|11B；source/target 各为 `kind<<13|entity`，result u8、skill u16、value u16、level u8；不可套99的10位目标布局|

`gateway/standalone.py` 现 BD 分支只用 `len(b) in (5,7)`，因此连 BD03+2B 尾部也会应用；下一生产实现需分 actor 严格长度再更新。它已把 index11/13 写入 `player.stats`，但只镜像 HP/maxHP；不要从不存在的 `player.mp` 猜值。BC03 已严格33B并写完整数组，现 vitals 事件只为10/12发出，若确认器接 BC 应直接观察完整 packet/update。本任务不改生产。

`gateway/client.py` 的身份位置：`connect()` 中 `identity=b[1:]; uid=identity[:4]`；选择角色后的局部 `slot=chosen['slot']`；`enter_zone()` 闭包将它们用于当前 `zone.envelope`。下一实现的98尾 owner/slot **只能由当前 GameClient 私有持有并内部编码**，不能接收网页 owner/slot、不能放进 world/SSE/日志/fixture、不能取旧 GameClient 的缓存。连接关闭清除私有施放身份；重新入图须绑定新 client/epoch。这里不归档认证数据、实际身份或原始98。

## 成功路径与满 HP

1. `CallSkill@807bb70` 取得当前技能等级及 SkillData，角色预检查在 `807c211→80a37a0`。通过关系/距离后 `807c2c0→807cee7` **先**写角色共享冷却时刻与 duration，再调用技能公式 `807c35a→804e650`。
2. 技能6的公式安装：`804d40f` 的概率 callback 为 `804dec0`（基础100）；负向 callback 沿默认 `804e830`（-1）；`804d62c` 把正向 callback 设为 `804e140`。治疗公式设置 target 标志1，按目标 HP/maxHP 截恢复量。满 HP 的公式返回值确实0。
3. **不能在公式返回处结束追踪**：包装 `804e7ae–804e809` 把正向返回0改成内部1，负返回值才归0。因而正常公式 result1 的满 HP 仍有正向量1，通过 `807cb68–807cbdd→807d0a8` 调目标的 SetAsyncSTS(index10)。`809c800–809c824` 把 HP+1 截到 maxHP，再无条件进入写属性/构造BD/发送；**无“新旧相等则不发”分支**。65535满HP也先饱和加法，不溢出变0。
4. 随后 `807c66e–807c6b4→807ca02` 对角色执行 `max(MP-consumedMp,0)`，调用 SetAsyncSTS(index11)。没有“满HP不耗MP”条件，也没有“MP相同不发”条件。已审静态 lv5 消耗70，但运行内存值未采样。
5. `807c6b4` 写输出 value，`807c77b–807c7d3` 构造并发送99；正常成功 result1。固定6的默认负向公式为-1，包装为0，99/9A的value来自该负向值，而非正向治疗量。因此正常固定6 value0与“是否恢复了HP”无等价关系，不应拿它做恢复量或成功谓词。
6. `807c7d8–807c885` 再构造9A，调用 `SendPacketToCompanySubZone` 的 excluded 参数为 caster ID。`80d0437–80d0454` 透传给 `80d0330`，`80d0350–80d0356` 对相等 ID跳过发送。**这条角色施放路径不会向自己发送9A**。其他施放者、怪物或范围技能有不同参数/路径，不外推。

因此，在没有其它活动交错的正常成功路径：本连接的发送调用序是 `HP BD → MP BD → 99(1)`；附近其他连接仅可能收到9A（以及其它可见状态消息）。满HP不会把顺序改成“99然后无HP”。同一发送入口 `80e47c0` 加锁把包加入发送队列；本报告证明调用相对顺序，不宣称已经对线上线程、网络分帧或网页事件交错完成验收。确认器可累计本次窗口中的HP/MP/99三个标志，允许应用层回调顺序不同；该容忍不能被描述为原服务端有随机排列的分支。

### 静态配置限定

T045 的 lv5 SkillData 短行证明 consumedMp70、coolTime4000ms。补充归档 SkillProperty 的技能6短块（MYD offset220，44B）：type03块头给 payload39B、padding1B；payload 起始零值压缩位图`8a02`，技能6，三个长度字符串，剩余非零数字 `01 0a 05 06 70170000`。按该表字段顺序对应 targetRangeClass0、positiveEffect1、effectIndex0、effectingStat10、maxLevel5、upgradeType6、rquireUpdateType0、learningGold6000、learningSP0。工具只复验此固定块，不做通用MyISAM解析、不用学习字段提供学习入口。`loadSkillProperty@8083e74–8083ee7` 把列4/5/6/7分别放 +27/+28/+29/+2A，对应单目标/正向/无持续效果/HP。此解码及安装表共同约束本报告的正常路径；**快照静态值不是运行内存配置**。

## 失败结果及状态变化

以下“未改”只指这一次施放路径，不阻止自然恢复、被攻击或其它服务器事件改变同一状态。

|结果/路径|这次 HP/MP|共享 server 冷却|确认处理|
|---|---|---|---|
|1 正常固定6成功|HP更新可同值，MP扣表值；先HP BD、再MP BD、再99|已更新|要求匹配99(1)+本窗口权威HP/MP观察；无own9A要求|
|2 MP不足|不进入HP/MP setter，无施放BD|不更新|匹配99(2)可 rejected；不等待HP/MP；忽略value|
|4 共享冷却未到|同上|保留上次冷却，不重置|匹配99(4)可 rejected；不能按value算剩余CD或自动重发|
|6 施放禁止、9 技能不可用|预检查早退，无本次HP/MP更新|不更新|6可拒绝；9建议使技能可用状态失效并同步；不是满HP失败|
|3 距离、5关系条件（前置路径）|早于治疗/扣MP|早于冷却写入|固定自疗正常不应出现3；保留raw并同步，勿扩大为任意目标支持|
|0 公式激活未通过|公式调用先于扣MP；此分支没有本次HP/MP BD|**冷却已写入**|不得当“完全无状态变化”；首版 unconfirmed→同步；不等不存在的HP/MP|
|14 技能抵挡分支|抵挡时跳过HP正向更新，但继续扣MP、发99(14)/广播|已写入|不能当免费拒绝；固定6 positiveEffect1+默认break100无普通抵挡扣率分支，仍保留未知/冲突处理，不实施通用14|
|身份/实体/地图状态早退|可完全没有99|看退出点，不猜|超时 unconfirmed→重认证快照；不重发98|

`80a3804–80a3830` 先比较MP再检查冷却，故同时MP不足与冷却未到时会先返回2。2/4值不可靠：`UseSkill` 传局部 `[ebp-0xe]` 给driver，driver只在 `807c6b4–807c6c5` 正常末段写它，预检查早退未写；`80b3a87` 拒绝仍读取该局部。不得显示其数值、推冷却、推MP或拿它做状态证据。

公式0路径在 `804e6f2–804e70b` 返回，driver `807c382–807c392` 早退，但冷却早已写完。基础100不证明在所有附加属性下永远不会公式失败；本报告不把成功前置属性修正展开成其它技能支持。原client `404135–404177` 对0/1/14设本地冷却，与“所有非1都无状态变化”不相容。

## 可实现的最小确认谓词

只接受 `{epoch, request_id, expected:{skill:6,level:5}}`；固定 caster3/target=self。锁内重验当前 client/world/epoch、完整被动技能快照确有6/lv5、alive、HP/maxHP/MP/maxMP已知且一致、无其它未决技能/资产/NPC/攻击/移动操作。静态70MP/4秒只能作为已审候选门禁/提示，服务器拒绝权威；启用前由主agent确认版本/配置适用性。满HP可允许，但应明确仍耗MP。

先建立唯一 pending 和 RX 序号屏障，再有界调用当前 GameClient 私有自疗发送一次；同request_id不重发。只累计 **同一 client/world/epoch、序号高于发送前屏障** 的严格BD03(index10/index11)，或严格BC03完整更新。BD没有事务号，属性立即权威应用，累计观察不是声称每一BD必由本次引起。99匹配且唯一pending才可归属。

`confirmed = matching_99.result == 1 AND hp_observed AND mp_observed`。

不要求 HP增加、MP恰减70、99.value非零、maxMP变化、own9A。HP/MP观察可在99之前到达，不能收到99时才开始等；同值HP算观察。9A既不是必需确认，也不能替代99。仅HP/MP、99(1)缺一项、未知结果、malformed、技能快照变化、发送异常/超时均不能声称完成；记录 unconfirmed/conflict 并重新同步，**不重新发送98、不回滚权威属性**。2/4（以及已审6）拒绝不要求额外BD；reject前若已有99成功等矛盾证据则冲突，单纯自然HP/MP事件不能反推“拒绝矛盾”。

这个谓词是保守的状态观察屏障，不是服务端事务确认协议。重连后不拿新epoch全量倒填旧请求confirmed；保留旧请求未确认结论并展示新权威状态。一次终态后仍遵守共享冷却，超时窗口必须以新连接/epoch封闭，不能“清pending立刻重试”吸收旧99。离线工具验证不同观察排列、同值HP、无9A、失败2/4无需BD、旧epoch/错目标不能确认；不模拟真实网络成功。

## 下一次最小真实样本

由主agent统一登记租约。先在已安排的正常入图被动确认6/lv5和HP/MP四值，安全静止位置、无战斗/资产操作，当前八宠与30物品保留。若已授权消费，一次满HP的固定自疗就是最小高价值样本：预计净耗70MP，验证同值HP BD→MP BD→99(1)，且本连接无需9A；不为样本制造伤害、耗光MP或连点冷却拒绝。若出现不同顺序、缺HP或配置差异，保存差异后暂停扩展，而非补发直到成功。

允许记录 epoch、单调收包序号/时间、固定skill6/lv5、target=self、发送次数及长度11；响应白名单99/9A/BD/BC、被动4A/46（其opaque尾不新增解释）。不记录认证包、私有owner/slot、实际身份或原始98。99拒绝value也不对外显示；可在受控非认证证据中保留原响应供字节核对，但不把它标成业务字段。成功后正常下线；发送后断线先恢复权威快照、旧请求保持未确认、不重放。冷却/MP不足拒绝优先自然发生或离线合成，不额外耗资源追覆盖。

## 复验

默认：`python3 -B tools/research_selfheal_confirmation.py`；仅仓库归档，无临时原文件依赖。可选：

```sh
python3 -B tools/research_selfheal_confirmation.py --full-source \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --root-image /Users/jun/Documents/lrmm/server-test/run/root-read.raw
```

原路径可换同SHA副本；整文件SHA与每个VA窗口复验。默认自校验不是重新认证原二进制，更不是运行验证。机器码窗口仅研究代码，无身份/认证字节；相关长函数的跨窗口控制流已以同SHA反汇编逐分支阅读，归档窗口不宣称包含整个服务端。

<!-- T053-ARCHIVE -->
```json
{
  "source_sha256": {
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a"
  },
  "anchors": [
    {
      "source": "server",
      "va": "0x804d290",
      "label": "formula default callbacks",
      "hex": "83c201c7400400000000c70020e80408c7800401000000000000c7800001000030e80408c7800402000000000000c7800002000040e80408c7800403000000000000c7800003000050e80408c7800404000000000000c7800004000080e30408c7800405000000000000c78000050000c0e3040883c00883fa207584",
      "sha256": "7256f74a80092b20b0f7bf7ff5247a1e245367c20f1d4432c845885a268fd586"
    },
    {
      "source": "server",
      "va": "0x804d408",
      "label": "healing probability callback",
      "hex": "c7413400000000c74130c0de0408",
      "sha256": "18744e0631afacdbf79ada2930548445ab7b76cb24b373125d531e83074fb57a"
    },
    {
      "source": "server",
      "va": "0x804d622",
      "label": "healing positive callback registration",
      "hex": "c7813402000000000000c7813002000040e10408",
      "sha256": "2b83bb0208864e2b2cb4c57b3e491836ece4ef01a93f4ff064c7bf1b292b1c9a"
    },
    {
      "source": "server",
      "va": "0x804d62c",
      "label": "healing callback",
      "hex": "c7813002000040e10408",
      "sha256": "8c34e840b7aa3c6e06b2f7fed617f6245998f614914209437d624b49c3ec5f9f"
    },
    {
      "source": "server",
      "va": "0x804dec0",
      "label": "healing base probability100",
      "hex": "55b86400000089e55dc3",
      "sha256": "7208a2ecb23a630d376f008d892c50195fc618d7084c8e0107403d9c657bbac5"
    },
    {
      "source": "server",
      "va": "0x804e140",
      "label": "healing positive formula",
      "hex": "5589e583ec0c8b4d148b4520891c248b5d1889742404897c24080fb75108c600010fb741060fb77b140fb74b1801c2b856555555f7ea0fb6450c8d72110fb7d10faff00fb7c78d040639d07e066629f90fb7f189f08b1c248b7424048b7c240889ec5dc3",
      "sha256": "a3cfdc3fc765608d7603b65681a80ea55783a45c6e760e9947f33160d0f1bc87"
    },
    {
      "source": "server",
      "va": "0x804e650",
      "label": "formula activation failure0",
      "hex": "5589e557565383ec3c8b7d108b5d080fb6750c0fb74730668945e00fb74742668945e20fb6471c8945d80fb7475e668945eac7042464000000e8721603008945e489f00fb6d08b0cd3f6c101740b8b44d3048b04038b4c01ff897c24080fb645d88944240489d80344d304890424ffd166837dea00742bdf45ead835c07b120850db042483c404d97df2dec90fb745f2b40c668945f0d96df0db5decd96df28b45ec3b45e47f190fbf45e231d23945e47c0e83c43c89d05b5e5f5dc3",
      "sha256": "e718bd3da5f65fa21e6ad27bc8a0a9084b5ae73cbaf687eebfd8e3684ac5cd81"
    },
    {
      "source": "server",
      "va": "0x804e710",
      "label": "formula value wrappers",
      "hex": "8b94f300010000f6c20189d10f85be0000000fb745e08945dcc7442414000000008b4514897c240c894424108b45dc894424088b45d88944240489d80384f304010000890424ffd131d231c983f8007c0b0f84a900000089c20fb7c88b45186689108b94f300020000f6c20175528b4520894c2414894424188b4514897c240c894424108b45dc894424088b45d889442404039cf304020000891c24ffd231d283f8007c04743c89c28b451c668910ba0100000083c43c89d05b5e5f5dc366908b84f3040200008b04038b5402ffeb9e8b84f3040100008b04038b4c02ffe92fffffff8b451cb201668910ba0100000083c43c89d05b5e5f5dc38db600000000b201b101e953ffffff90",
      "sha256": "b1337a91c291ea6886e9f8fe11b84e652da2b2f9d44431388ebde7d2ffeec6b9"
    },
    {
      "source": "server",
      "va": "0x804e7f3",
      "label": "positive zero becomes one",
      "hex": "8b451cb201668910ba0100000083c43c89d05b5e5f5dc3",
      "sha256": "df0ce4200cb5dc93c00f9203d013ab29265fce8735a01d619ef115cbc7243393"
    },
    {
      "source": "server",
      "va": "0x804e830",
      "label": "default negative minus1",
      "hex": "55b8ffffffff89e55dc3",
      "sha256": "170c1252749e23ff2d20c21581f444ad0e005e6da509c7d123c734c6d63d91ae"
    },
    {
      "source": "server",
      "va": "0x804e3c0",
      "label": "default break100",
      "hex": "55b86400000089e55dc3",
      "sha256": "7208a2ecb23a630d376f008d892c50195fc618d7084c8e0107403d9c657bbac5"
    },
    {
      "source": "server",
      "va": "0x804e5a7",
      "label": "break rate dispatch and positive bypass",
      "hex": "8b8cda00050000f6c101740e8b84da040500008b04028b4c01ff81e6ff0000000fb7c78974241c8b751c894424180fb7463089742410894424140fb645f18944240c0fb745f2894424088b4510894424040394da04050000891424ffd189c66bc33880b8487c250800751e8b451c80b8840000000277120fb7407a6685c074099829c68db600000000c7042464000000e8c416030039c60f9fc083c42c5b83e0015e5f5dc3",
      "sha256": "97875f17d7dd7c68816fa50845e1b15b304459adcf34ec0bded2f18842fb4a3a"
    },
    {
      "source": "server",
      "va": "0x807c1eb",
      "label": "hero precondition dispatch",
      "hex": "0fb7c00fb7db8944240869c390da01000305dc051009894c2404899d34eeffff83c06c890424e88a750200e983fcffff",
      "sha256": "d5b2bb461d0a27103db93da3ddcec41d09073051015d8ef9ca9d3e2ec33a8bf3"
    },
    {
      "source": "server",
      "va": "0x807c2c0",
      "label": "cooldown precedes formula",
      "hex": "80bd69eeffff03c645f3018b75d00f84130c000080bd69eeffff040f84b600000080bd69eeffff02772d698534eeffff90da0100699574eeffff5405000001c2a1f40510090315dc05100989827807000089b27c0700008d8db4feffff8b953ceeffff8d45f3894c240c8b4d08894424188d45ee894424148d45f0894424108d853cffffffc744241c0000000089442408895424048b01890424e8f122fdff80bd38ffffff02888565eeffff77140fb647293c0e0f84950b00003c0b0f848d0b000080bd65eeffff0174600fb6b565eeffffe910f9ffff",
      "sha256": "bf1e8c14c0fd4700daf8ac0f394ed3fb33586c3a946080225dc6f99e4bd0133b"
    },
    {
      "source": "server",
      "va": "0x807cee7",
      "label": "hero shared cooldown writes",
      "hex": "698d34eeffff90da01008b15dc051009a1f405100989b4110c8b010089841174d80100e908f4ffffbe05000000e98eedffff",
      "sha256": "a4723ed175bee38f94e6ce34871ba3aa8aa748656505d7b6eaf371ade0578e6a"
    },
    {
      "source": "server",
      "va": "0x807cb5b",
      "label": "positive stat then negative and MP flow",
      "hex": "e8201afdff84c00f84680200000fb74dee6685c90f8488000000807f2800752080bd38ffffff0277170fb78530ffffff6683f8640f8ec302000066c745ee0000807df3000f84360500000fb6855feeffff0fb75dee0fb78c45b4feffff89c60fb7d30fb7c101d03d000001000f9cc0660fb6c083e8018d141909c280bd6deeffff030f84c504000080bd6deeffff040f846e04000080bd6deeffff020f86200400000fb74df06685c9745580bd5feeffff0a0f84160600000fb6855feeffff0fb79445b4feffff89c389c889d16629c16639c219c0f7d021c180bd6deeffff030f84b705000080bd6deeffff040f846205000080bd6deeffff020f861605000080bd5eeeffff00c68568eeffff000f8593000000807f28000f85f5f9ffff",
      "sha256": "bfd5fa0fd2e20a7bbca1489e4b63f27bf0aad8bbaad92b3f32bbd743504d8b06"
    },
    {
      "source": "server",
      "va": "0x807d0a8",
      "label": "target hero positive setter",
      "hex": "0fb7c289f1894424080fb6c1894424040fb7856eeeffff69c090da01000305dc05100983c06c890424e84af60100e922fbffff",
      "sha256": "0a20ae3fb0636ec3bfe21feee630bf680ef9073cd36ce2cf01525d4d9b7502c7"
    },
    {
      "source": "server",
      "va": "0x807c66e",
      "label": "MP subtraction and output write",
      "hex": "80bd87eeffff04743d0fb79552ffffff660fb645c789d16629c16639c219c0f7d021c180bd69eeffff030f846403000080bd69eeffff040f841103000080bd69eeffff0276408b45100fb79566eeffff80bd65eeffff01668910747780bd65eeffff0e746e",
      "sha256": "36949568152bad7ff553bbb81e9e97542ee1df13c1970ead9a13f8eabecf3ddb"
    },
    {
      "source": "server",
      "va": "0x807ca02",
      "label": "hero MP setter11",
      "hex": "0fb7c189442408698534eeffff90da01000305dc051009c74424040b00000083c06c890424e8f4fc0100e983fcffff",
      "sha256": "e1f43c131f40889f50138eec5b38602bddb235950213869420c43546c6e373dd"
    },
    {
      "source": "server",
      "va": "0x807c741",
      "label": "alarm before excluded broadcast",
      "hex": "8b85d4feffff8dbda6eeffff893c2489c68b85d8feffffc1ee0389c3c1eb03e87b0f050080bd5deeffff000f856301000080bd87eeffff04745de8d03300000fb78566eeffff8b8d3ceeffff8b9554eeffff893c24894424180fb68565eeffff894c24148b8d44eeffff89542408894424108b8538eeffff894c24048944240ce83a1c05008b8548eeffff897c2404890424e8e87f0600893c24e8b0ff04000fb68558ffffff8b953ceeffff8b8d38eeffff893c24894424200fb78566eeffff895424188b9548eeffff894c24108b8d44eeffff8944241c0fb68565eeffff89542408894c2404894424148b8554eeffff8944240ce8451b05008b8548eeffff89f28b8d4ceeffffc744241802000000c744241402000000894424100fb6c38944240c0fb6c2894424080fb68100c02508897c240469c05ca22b000305e0051009890424e8263b0500",
      "sha256": "20547dfde9cb37f74d2da716f4dbb9c3c2d791800cb9c4af4e2edc625ed37aba"
    },
    {
      "source": "server",
      "va": "0x807cdd0",
      "label": "blocked14 proceeds to MP",
      "hex": "66c745f00000c68565eeffff0ec68568eeffff00e986feffff",
      "sha256": "6c8e386dfdbf2f9b0285c0b796cb960daa81bd7c30893ff46f0aa951fdead314"
    },
    {
      "source": "server",
      "va": "0x809c720",
      "label": "hero setter clamps and always sends BD03",
      "hex": "5589e583ec28895df40fb65d0c8b45088975f80fb77510897dfc80fb0a8945f00f84ba00000080fb0b0fb7fe0f848e0000008b45f00fb6db6689745852c70424c0092508e827000300c7442404bd000000c70424c0092508e853000300c744240403000000c70424c0092508e83f000300895c2404c70424c0092508e82f000300897c2404c70424c0092508e8af0c03008b55f0c7450cc00925088b5df48b75f88b7dfc8b82d0ae01000fb7400289450889ec5de9e77f04008db426000000008b55f00fb7426c6639c60f8662ffffff0fb7f889c6e958ffffff8db6000000000fb7406a6639c6760289c60fb7fe0fb7c0897c2408894424048b45f0890424e84cf2ffffe929ffffff",
      "sha256": "a4ee7ffc2fdf2027711904bdd5d06f2c3249444f57f0c8a1d819ae69423fabf9"
    },
    {
      "source": "server",
      "va": "0x80a37a0",
      "label": "preconditions2 4 6 9",
      "hex": "5589e583ec18895df48b5d088975f80fb6750c897dfc0fb77d10e891c3fdff80bbd7ae0100007412b8060000008b5df48b75f88b7dfc89ec5dc380bb39d801000075e580bb9c8901000075dc89f03c20773989f20fb6c28d044080bc83dc87010000742766397b68b80200000072be8b8308d801000383a08a01003905f405100919c083e00383c001eba2b809000000eb9b",
      "sha256": "d47e13d8798c6a745502f3a97d29c25946982782d4ecb497895eefe3c5523278"
    },
    {
      "source": "server",
      "va": "0x80b39a0",
      "label": "outer stack initialization excludes output",
      "hex": "5589e557565383ec4c8b4508c745e4000000008b4d08c745ec000000000fb67510c745e8000000000fb65d0cc745d8000000000fb77d14c745dc00000000c745e000000000",
      "sha256": "17de013ab1c91eb8246b451723b3ae98fc231aa5cd137d0d674ca80728a35ebf"
    },
    {
      "source": "server",
      "va": "0x80b3a69",
      "label": "outer failure reads output and sends99",
      "hex": "8d45f289442408a1c0ae2508890424e8f380fcff3c0189c20f84a00100000fb745f2895c2414c744240403000000c70424c0092508894424180fb6c289f2894424100fb7c78944240c0fb6c289442408e842a901008b4d08c7442404c00925088b81d0ae01000fb74002890424e8e50c0300",
      "sha256": "820623674fb19acfa64bceb515f9ee58289fc5375d9b863ec272e26b93041d8c"
    },
    {
      "source": "server",
      "va": "0x80b3b53",
      "label": "target hero validation early returns",
      "hex": "0fb7c73b05240410097d8269d090da01000315dc051009807a6c000f846cffffff80ba43af0100010f845fffffff0fb78288000000663b411c0f854effffff807a01040f8544ffffff8d4a6c8b81d0ae01000fb74002c645db018b91d0ae0100668945d88b42048945dc0fb642088845e00fb7411cc645da03668945e2e95bfeffff",
      "sha256": "d4a77c507627db15a01b7d46f72c7418698ae96146935850b8fcdcad160606ec"
    },
    {
      "source": "server",
      "va": "0x80d0330",
      "label": "broadcast per-subzone exclude loop",
      "hex": "5589e557565383ec0c8b7d108b450883ffff74398b58108d700839f3742766900fb7431039f8740f8b550c89042489542404e859440100891c24e859cbf7ff39f089c375db83c40c5b5e5f5dc38b58108d700839f374ee8b450c894424040fb74310890424e826440100891c24e826cbf7ff39f089c375df83c40c5b5e5f5dc3",
      "sha256": "e72f526a555e7141b3204e85ec0c6dd6e7179b030d9893a05a841e59b0e99a74"
    },
    {
      "source": "server",
      "va": "0x80d0350",
      "label": "broadcast excludes source",
      "hex": "0fb7431039f8740f8b550c89042489542404e859440100",
      "sha256": "9d65a38648fb9bfb591d1c8264fd3db47ac5392ef88abc075a75be0f5262de9b"
    },
    {
      "source": "server",
      "va": "0x80d0437",
      "label": "broadcast excluded argument forwarding",
      "hex": "8b451883c3018b550c894424088d460881c68015000089542404890424e8d7feffff",
      "sha256": "d6e4d428bd5391ccf09850d972ac3f38cc0b9e6662db29f8a6e1aa3c70640386"
    },
    {
      "source": "server",
      "va": "0x80e47c0",
      "label": "send queue locking",
      "hex": "5589e55383ec148b45088b5d0c6685c0750683c4145b5dc3668983081000000fb605047c2508891c2489442404e88e7ffeff891c24e8868cfeffc704243c041009e8f284f6ff895c2404c70424cc051009e86a1bf7ffc704243c041009e8c681f6ff0fb605047c25083cff741383c001a2047c250883c4145b5dc3908d742600c605047c25080083c4145b5dc3",
      "sha256": "377f383d1be7cf86f03d7f9c131976c558210714226c3deb8bf5b8403c33d389"
    },
    {
      "source": "server",
      "va": "0x8083e74",
      "label": "property columns4 to7 mapping",
      "hex": "8b45d0c744240804000000890c2489442404e87569fdff8843278b45d08d4dd8c744240805000000890c2489442404e85869fdff8843288b45d08d4dd8c744240806000000890c2489442404e83b69fdff8843298b45d08d4dd8c744240807000000890c2489442404e81e69fdff3c0d88432a",
      "sha256": "1d3ee8fff0f6e10a25f9abd9b28cc3852c3ac26f4548bf00d7ca8f59d44a3235"
    },
    {
      "source": "client",
      "va": "0x404135",
      "label": "native result0 1 14 local cooldown",
      "hex": "83e80056668bb2de769800740848740583e80d752d66890ddc755300ff1520b2510080fb03750c0fb7ce03c1a3fc0e5500eb0f0fb7d60fb6cb03c289048d000f5500",
      "sha256": "ebfdcab8d4c645a13b5648c4f64ab8793494c9437142b57bc699a6bf49d88abb"
    }
  ],
  "static_rows": [
    {
      "table": "s_SkillProperty.MYD",
      "offset": 220,
      "hex": "030027018a020609e6b2bbe68488e69caf087431313131313130087431313131313130010a05067017000000",
      "sha256": "ecca55a92f46d02e84daca991353e9ea44fa0c63f31d1873263c1b0a2e1dc4a5"
    },
    {
      "table": "s_SkillData.MYD",
      "offset": 576,
      "hex": "ff0605460800460000000000a00f0000",
      "sha256": "3f61abaaa245d4d6968208a653a19113234b9ba9d5aa84a31097c591c29b2a08"
    }
  ],
  "table_sha256": {
    "s_SkillData.frm": "9f4bf2563f0bf8269510253dc9993031daaade0ff3ae376fbe3ebc32900c0835",
    "s_SkillData.MYD": "5d1e9b9d12dd39de495010fcc305ea26f8399567246d8c2ffd408a127dfac9fd",
    "s_SkillProperty.frm": "3cf2b4ec7c827d37cd1ec66daec5b8824086071c7418fdd8fc0e5136dcecdb60",
    "s_SkillProperty.MYD": "412ff925becf4b2eaf231577a8010a6d890b8f8efa10dc5dfc21d304918afea9"
  }
}
```
