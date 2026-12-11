# T1796 session08 → entry09 正常重登保存补充审查

2026-12-11，接收新增授权的冻结`var/daily-loop/entry09/{state.json,packets.ndjson,manifest.json}`后独立离线核验。未访问API、浏览器、journal或实服，未修改生产或旧原证，没有SQL或提交。第一阶段`result01.json`与`review.md`保持原样；其中“待entry09”是当时结论，由本补充更新，不回写历史。

**本次正常重登保存核验通过。** entry09为新登录epoch1046、map057、ready/connectedtrue，30行冻结入图包。仅zone64入区和69入图确认各一次，manifest game_posts0；无移动75/76、经济85/BE或宠物操作响应。不以UI或历史operation为保存依据。

`audit_save.py`复用已审纯字节读取函数，独立解码66、六67、68、4A、46、43和44，与prelogout08及entry09逐字段/逐字节比较；manifest两个文件SHA亦核对。

| 核验对象 | 原包支持与结果 |
| --- | --- |
| 角色与GP/XP | 1046原66全部解码公开player字段与entry09一致。name/type/level/gold/color/experience/base_experience/next_experience/budget/完整14stats/free_points/nickname/appearance/hp/max_hp/guild/effects均与prelogout08一致；GP26663206，XP119268，level22，HP79/79、MP15/15。 |
| 运行时entity | 本次前后均22，独立记录，但明确不作为应持久化字段要求或稳定身份承诺。 |
| 位置 | 1044最后75 `75696a686a1972bc22` 的target104,106，与当时confirmed owner_motion_eligibility和1046原66的cell104,106一致。prelogout08.player.cell177,85是旧初始入图坐标，不作末态。 |
| 背包与装备 | 1046原68完整21个背包记录、装备空，与prelogout08逐槽、8字段、槽集合一致。HP3704槽19×2；MP3705槽13×1；叶357槽20×4；21/22出售槽没有重新出现。 |
| 六宠 | 六个原67均121B，去opcode后的120B全部逐字等于prelogout08及entry09记录，逐个SHA核对；不屏蔽未知字节。269、208、208、341、327、278六只仍在口袋1:0..5。主战208位于1:1，level23/XP128369、HP226/226、MP64/64。 |
| 技能/SP | 原4A六记录逐项一致：1/lv2/SP8、2/lv1/SP3、3/lv0/SP0、4/lv0/SP0、7/lv1/SP5、8/lv0/SP0；原46可分配SP5。4A各记录末尾未定义字节不解释为业务字段。 |
| 任务/合成 | 原43任务`{1:2,2:2}`；原44十项`[0,2,0,0,0,0,0,0,0,0]`，与退出前/重登状态相同。 |

46有两条同epoch/同received_ms/同hex的捕获行，只是其中一条多redactions元数据；作为一个唯一SP观察处理，不推成两次更新。原件未去重修改。宠物运行代次和projection/origin等元数据不当作保存字段，但本次**完整120B未删任何字节**；不使用活动宠的历史origin冒充当前存档。

本次正式辅助运行exit0，stderr为空，没有新的断言失败。第一阶段记录的探索性record_hex读取假设错误及其它原失败均未删除。该结论限定为这次完整正常重登入图保存；不证明SQL耐久性、长期持久化、任意故障切点或完整客户端已完成。主代理后续同步/退出不在本冻结entry09审查范围。

命令：

```text
python3 -B docs/evidence/t1796-session08-economy-save/audit_save.py > docs/evidence/t1796-session08-economy-save/result02.json 2> docs/evidence/t1796-session08-economy-save/audit02.stderr.log
```

| 文件 | SHA256 |
| --- | --- |
| audit_save.py | `7924aa619215d4b7f9c5b2afcea60515be47b0bc3557995492b73072b8f2da1f` |
| result02.json | `09560010756e8cfa277373adb8c91a63f85e44924d12bdd6b7a90018fa4bd372` |
| result01.json（原样） | `2e8cb7280c156764f6a025d612cc75a33a833a34c1bf2c1d01ec44740ec0e80f` |
| entry09/state.json | `390216d2413fc14e2077973769e93301e2e800bb00247f0ca4c60dbda5ff17c9` |
| entry09/packets.ndjson | `ecf1e7b9f0c825ad00534e7c34bc6be4254ea5d57a48336beb0ae7966b326003` |
| entry09/manifest.json | `779d4c0f78fa3f23f03d22308d3733dae53c6ed79a06bc05b69b94b4afb06670` |

结果中另列全部输入/依赖SHA、六宠120B SHA、完整解码字段、最后75和实体ID边界。仅新增本目录补充，交还后停止写入。
