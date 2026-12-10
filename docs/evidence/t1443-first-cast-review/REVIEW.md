# T1443 — actual 874 独立有限审查

结论：原始实际两笔均有完整确认，结束尾段未发现额外资产变化。原 report 的 `failed / Unknown/forbidden transaction or movement RX` 必须保留；触发点是旧 helper 不接受真实结束45紧随的主人BC。未完成硬刷新、resync、新entry恢复或SQL保存，不把整段改称 passed。

## 原件与执行来源

- report SHA256 `979537e246345e01d6e0f83c4d71f09e05909df6fad58ea4b6e6f27534402b67`。
- packets SHA256 `92525b5df1f9cc2033fedf8408da3d10c8902637baf8eabc3621c02a6916c26a`。
- execution-sources.tar.gz SHA256 `1c87c22a7a9f15dc3134e73d7f66edda6a084fb694ebc6ebfbd20cc0b0e6716a`；611普通文件集合与 report/source-members 完全一致，每个成员逐SHA核同。
- 所有实际重放用本目录 `frozen/` 中原tar源码。原 single7_assets SHA `f8c486843708678910ef3e16eb6f8dd8e66c7bd33aa886f1d0fc3607bab5987d`；没有使用T1442修后helper，也没有导入root外壳。
- `cipher-table.json` 不在这611项中。为原protocol模块导入，另复制公开静态表并核既有SHA `6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792`；本审计不执行frame/crypt、不解密认证、不连接任何端点。73个实际加载本地Python模块均来自冻结tar并再次核SHA。

## 交易与资产重放

`audit.py` 使用原 `SkillAllocationIntent`、`SelfEffect`、完整entry/pet/inventory解码器，分别用root和driver各自before快照重建四个proof。完整receipt、body/UUID、实际after和原raw逐项一致。root和driver before时钟不同，未假称其完整对象相同。

1. 唯一 `/api/skills/allocate`：skill7/points5，expected lv0/allocated0/SP8；原 `460300` + `470001070105000000000000`，SP8→3、7lv0/0→lv1/5，完整confirmed。
2. 唯一 `/api/skill/self-effect`：expected skill7/lv1/MP15；原 `bd030b0500`、`99166c0107000000`、`4503160000010705`，MP15→5、owner22效果7:5开始，完整confirmed。

十个fresh至cast已保存快照通过旧完整资产门；七个root fresh/arm/dispatch/result记录的完整原包replay均重新生成并核同。真实SSE快照上下文依次1007/1030/1038/1044，同epoch874/entry_generation45/retry2。原RX无绝对SSE收包序号，未把raw ordinal冒充该序号。

34原捕获保留，不通用去重；仅按原capture实现识别两组相邻同时间46双捕获，逻辑32包。六个原67均完整120B记录，后续同entry六宠完整decoded/raw不变。库存及其所有duration、44合成技巧、quests、drops、GP7978624、XP、身份/地图/位置和其他受保护资产核同；没有套用slot0九timer或跨entry豁免。

## 实际结束尾段（独立重放，不改旧helper）

cast快照之后全部三包是：

| received_ms | 原包 | 完整解释 |
|---|---|---|
| 2336518013.729416 | `bd030b0600` | owner MP5→6，现有自然回复reducer单调有界核同 |
| 2336520093.4345 | `4503160001010705` | owner22 skill7/effect5唯一结束；原SelfSkillEffects reducer得effects空、known_absent=[5] |
| 2336520095.663958 | `bc030000110005000f000500030003000100050000004900060049000f004a0004` | 完整33B主人BC |

BC全部14stats为 `[0,17,5,15,5,3,3,1,5,0,73,6,73,15]`，free_points=74、budget=4，均严格等于上述BD/45重放后的前像。按原Standalone BC字段映射检查，最终整个player及skill_effects与 `root_failed_current` 精确一致；latest全对象未变。cast→failed的world只有player/effects变化，其他world字段全部相同，两份confirmed业务receipt没有降级或丢失。

旧helper原样对实际failed快照仍抛同一消息，见 `original-helper-failure.log`。这里证明的是本次具体BC没有新增属性/预算变化，并非将所有BC加入白名单；不证明活动宠回退问题已修复。

## 请求、取消、认证与关闭

五个HTTP请求依次login/select/allocate/self-effect/logout，全部200。业务body与真实收据精确绑定；zone业务send计数仅72一次、152一次，加正常entry100/105各一次。两次取消记录zero POST，整个请求账本没有多发；没有resync、移动、购买或其它业务请求。未到硬刷新阶段，不能声称其通过。

一份认证metadata绑定slot2/1707120702、selection9、epoch874/retry2、前次close872；login/manager原metadata顺序和唯一成功选择核同，无manager拒绝/超时重试。实际起止UTC在root的180秒租约内。全部34原raw最后一包早于最后online快照；捕获账本中无其后晚经济包。

原terminal及root随后保存offline-after均为offline875/empty world/empty latest/no pending/not ready/not connected；last_close874完整login/manager/zone三角色。新released lease与root-close-audit精确绑定原report/raw和close-audit SHA。该root关闭记录明确full actual review pending，没有用它替代上述独立全资产审查；本agent没有另做在线attest。

## 验证与保留边界

运行：`.venv/bin/python var/t1443/audit.py`。最终 `audit-06.log` exit0，766项有限断言（其中611为归档成员SHA，73为已加载冻结模块SHA），不是766个新增产品测试。`audit.json`含完整可机读结论、四份重建receipt/raw、尾包、源依赖和检查项。

原本地审计失败日志全部保留：01/02为独占副本缺静态cipher表；03/04为审计比较器错用拒浮点的strict_equal比较合法started_ms/latest时钟，核完整JSON相同后换原raw_equal；没有修改执行源或实际报告。05首轮完整通过，06仅补root记录/认证/租约的有限核对后通过。

仅此一次真实分配和施放得到确认。未验证新entry恢复、硬刷新、SQL/保存、战斗收益、Windows或活动宠债务；不补发任何消费。所有产物只写var/t1443，原件保持。
