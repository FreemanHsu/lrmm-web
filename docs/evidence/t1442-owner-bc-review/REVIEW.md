# T1442 单7结束 owner BC 窄适配候选

候选已经有限离线验证，未修改公共源码、原报告、原raw或执行归档，未重施放、恢复、登录或执行任何网络/SQL。原T1433-02仍为failed，正常退出875，实际未resync；不能把本次离线接受改写为原流程成功。

## 确定事实与字段来源

实际874先唯一5SP分配confirmed；单7lv1的相邻BD MP15→5、99成功、45start俱全。后续原`bd030b0600`在2336518013.729416ms给出MP6；原45end为2336520093.4345ms；下一捕获原BC在2336520095.663958ms（约2.229ms后）：

`bc030000110005000f000500030003000100050000004900060049000f004a0004`

生产`gateway/standalone.py:856`明确owner03为**33B**：14×u16 stats，u16 free_points，u8 budget。实际分别为`[0,17,5,15,5,3,3,1,5,0,73,6,73,15]`、74、4，逐字段与原66及此前BD已重建状态完全相同。它没有synergy字节；31B宠物BC的synergy布局不能挪用于owner。`gateway/pet_control.py`亦明确其parser排除playerBC03。

候选复用现有`test_self_effect_family_live.haste_bc`完整owner解码器（同33B结构），不另造协议。原611源tar中single7 helper、该decoder所在flow、Standalone三成员均按原report source_sha256核同；其余608源码不在本任务重复审计范围。

## 最小改动

`candidate.patch`仅扩原single7 helper：

- 新`_owner_bc_repeat`要求完整14stats、free_points、budget严格等于当时已重建owner。BC本身不允许增加或减少任何vital，不替代MP减10原BD、99、45或原自然BD。
- 同entry仅接受唯一、紧邻原单7 action1结束45的ownerBC03复述；此前/无end/重复/错actor/长短异常/其它BC均停止。这是本次有证范围，未推广成任意BC许可。
- 核验后只从既有静态entry比较副本移除已证明BC；实际原包、计数、输入不改。返回`owner_end_bc`保留完整decoded/raw/time证据。
- 恢复旧尾包处理同样允许该精确复述；最终仍由完整entry重放核其顺序和唯一性。新66不得借此回退MP，BC不能当恢复ACK。
- 全六宠、68/8326 duration、44、全部旧技能、GP/XP/budget、代次、请求/send和时界保护保持。

## 实际与合成验证

`check.py`首轮9项通过，`check01.log`保留。实际读取874的原report/raw，重算root与flow各自不同before的allocation/cast五键proof并与原件完整相等；全部已记录在线快照按当时2/3/4请求前缀重放，最后`root_failed_current`完整资产通过，`effect_ended=true`、`recovered=false`。输出`actual874-observation.json`及`actual874-snapshots.json`；不会为原件添加缺失的recovered阶段。

合成反例：逐个修改14stats（含非vital、HPMP/maxHPMP）、free_points两字节/budget/actor/31B宠布局/截短/超长；删自然BD后同步调计数；无结束/错序/重复BC；库存时效/宠/GP变动，均拒。删原MP→6的BD后，虽BC仍合法且公开after一致，仍因其不能独立解释vital变化而拒。输入不变检查通过。

额外一次明确synthetic新entry恢复用既有fixture构建，检验真实874尾BC可以被严格核验并连接到相同MP6新66；**这不是实际恢复或保存证据**。

`compatibility02.log`：以精确候选overlay运行既有13项single7 helper测试全部通过，不改公共模块或测试。原执行helper对实际末态的原`Unknown/forbidden transaction or movement RX`已复现，`single7_assets_before.py`和`original-failure.log`保留。

## 固定指纹与边界

- 原report：`979537e246345e01d6e0f83c4d71f09e05909df6fad58ea4b6e6f27534402b67`
- 原raw：`92525b5df1f9cc2033fedf8408da3d10c8902637baf8eabc3621c02a6916c26a`
- 原执行helper：`f8c486843708678910ef3e16eb6f8dd8e66c7bd33aa886f1d0fc3607bab5987d`
- 候选helper：`caac386352d43735413a54222d3bca89e93024765ad48716dda4b132e5d5a4cc`

全输入/选定执行源指纹见checks.json，产物见SHA256.json。没有推断减伤收益、synergy变化、保存ACK或全局活动宠生命修复。候选供root审查；实际874已完成的分配与施放不得重演。任务结束停止。
