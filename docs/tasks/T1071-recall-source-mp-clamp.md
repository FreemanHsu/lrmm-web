# T1071 正常召回源 BC 的有限 maxMP clamp 分类

T1068 preparation01 的 epoch744 正常 UI 召回 active0/resource543，原包先 BC 将 MP/maxMP 从 295/295 改为 211/211，再由 53/8E/67 确认进入口袋0。原 T1067 将任何 MP 降低停止，因此该实际报告仍为 failed，不修改、不重演。T1070 固定原函数证明 BattleOff 清除主人出战效果后重算，SendRefreshSTS 将当前 MP 限于新 maxMP。这是实际召回源属性事件，不是持久化通过证明。

本次仅在有限准备组件当前 PetRecall tracker、53 前仍在原 records 的源 BC 上识别精确窄门：源槽、generation、epoch 一致；完整装备 profile 为 543/三槽/[3709,3709,3709]，或 2035、2034/三槽/[0,0,0]；newMaxMP = new.stats[4] + 10 且无 u16 溢出、严格小于紧邻 BC 前 oldMaxMP；newMP = min(oldMP,newMaxMP)。源 HP 仍禁止下降；BD、非源、跨 entry、任意 MP 下降、未知 profile 不豁免。原包全生命周期、53/8E/67、完整8宠/经济资产和有限 timer 校验保持。

符合该门的独立报告项为 `source_mp_clamps`，classification 固定为 `actual_recall_source_max_mp_clamp_not_persistence`，含源 actor/generation/epoch、前后 MP/maxMP、stats[4] 和实际原包。所有 persistence_verified 仍为 false，活动 HPMP 持久化债务仍未解决。

验证：25 项专项单元测试通过（原21项，加三种 profile 正例和错 maxMP/任意减 MP/HP下降/u16溢出/非源/BD/跨entry/未知profile 反例）。固定 actual744 原 report/raw 离线回放确认仅一次该分类，纯 PetRecall confirmed、其余7宠保持、protected_differences 为空；原 actual01 failed 与两个输入 SHA 保持。未访问实服、DB、网络，未修改共享代码、缓存、服务或 root 报告。

证据：本工作树 `var/t1070-recall-source-review/{review.md,source-review.json,manifest.json}` 为原函数/字段/来源 SHA；独立 `remaining-synergy-review.md/json` 为剩余协同条件检查，未放宽非源门。`var/t1071-recall-clamp/{unit-first.log,replay_actual.py,actual-replay.log,actual744-offline-classification.json,manifest.json}` 为此次离线分类与清单。T1067 所有原件保持，其旧清单继续描述其原交付版本。

原函数精确式并非对所有资源或装备普适：XHENCH::Refresh 会累加装备 maxMP，原服务另有百分比效果及 u16 行为。本门只允许已审三种 profile 的 stats[4]+10、无溢出的子集；若未来结果不符即停，不能凭实际确认扩宽其它 vitals。
