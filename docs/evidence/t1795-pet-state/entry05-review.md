# entry05：session04 独立登录保存核对

**通过。** 冻结 epoch1022/057 的新66、六67、68、4A、46、43、44，逐项证实 session04 复活与召回终态的完整所选资产已在这次独立正常登录恢复。不是只比较客户端旧缓存；新原包解码、当前投影、revived04 和上轮 next-login-reference 四者严格相等。

输入只限 entry05、revived04 冻结 state/packets/manifest、已有 session04 参考及其输入指纹。SHA 在 `entry05-inputs.json`；原输入 manifest 验证通过，revived04 与 session04 原指纹仍相等。脚本 `entry05-check.py` 首次执行通过，结果 `entry05-result.json`，stderr 为空。只新增本目录 `entry05-*`，旧文件及旧 SHA 均未修改。

| 保存范围 | 新原包核对结果 |
|---|---|
| 角色全部字段 | 原66第1行与两份终态参考、当前player完整相等：Lv22、XP102368、GP20922950、free84，完整14项stats及身份/外观等不变，HP79/MP15/max79/15。 |
| 地图与位置 | 057/(89,108)，与上轮复活66一致；没有借用旧练习区cached位置。新66自己的server_tick577032145、received_ms2413158707.82925与当前clock相等，未复用旧时钟。 |
| 背包和装备 | 原68第9行给出的完整inventory全部字段严格相等；slot19 HP3704×2、slot21 MP3705×1、slot20叶357×2，slot13银铃已无，其余所有物品/装备字段保护。 |
| 技能、SP与其他所选项 | 新4A第10行、46第11行、43第2行、44第13行与旧终态及当前投影全部相等，SP5。 |
| 六宠 | 新67第3–8行逐条120B完全相等，包括96..99；没有使用时间字节例外。所有业务字段、14项stats、XP、装备、原始hash均核对。普通208在pocket1，Lv22/XP111469/HP211/MP62/max211/62。 |

唯一宠投影差别是重建运行时 generation：pocket0 从2到1，pocket1从8到2；另外四宠投影完整相等。原120B没有任何差异。纯 PetLifecycle 回放的新完整六宠字典和 roster revision 也与当前快照相等。这些运行时编号不构成宠记录保存回退。

原始包25行全部属于1022，时间单调；第11/12行是46同一接收事件的双路径记录（第二条仅缺空redactions字段），保留原始两条并按24条逻辑消息核计数。仅65/CE各1未存正文，符合现有连接/入图捕获边界；其余RX计数完全闭合。发送计数仅64/69各1，没有本次业务发送计数；未取得任何原TX正文。

capture精确边界：manifest采集时间 `2026-12-11T11:11:24.980605+00:00`；快照 `bridge_ms=2413179218.236333`，首包 `2413158707.82925`，末包 `2413158946.488208`，末包距快照约20271.748ms。文件没有快照之后的尾包；不把这段静默时间当业务状态缺失或产品故障，也不作新的超时预算判断。新会话单zone、无handoff；transport仍携带上轮attempt1016 complete关闭元数据，此项不是1022已经退出的证明。

新 `pet_operation/inventory_operation/shop_operation` 均为null。`skill_operation` 仍保留 epoch1019 的已确认记录，且明确 `prior_session=true`；它不是1022新施法或新的交易ACK。当前combat为空、角色effect为空。

这次新登录证实：session04技能/药品消耗之后的MP药余量1、死亡后XP102368、复活HP/MP79/15、召回后六宠口袋记录以及全部上述保护资产均被重新读取。它不证明SQL/队列ACK、长期耐久性或未选字段；不改变session04打怪失败、没有击杀结算的事实，不宣称完整玩法循环或历史HP/MP回退问题已经解决。没有读取entry05之后的路线或实时日志。

重跑：`python3 -B docs/evidence/t1795-pet-state/entry05-check.py`。脚本仅本地只读，结果写stdout。新增文件指纹在 `entry05-SHA256.json`。
