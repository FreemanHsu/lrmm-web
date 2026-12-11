# T1724 · 普通成长的显式未满HP范围

实际944完整成长回口袋后177/182HP导致旧满血checkpoint正常提前停；原GrowthBudget与growth_health本就允许active208高于半血，并锁存主人首次受伤、宠曾半血或死亡。当前slot2未持已有宠治疗物品，不能将8115复活卷轴用于variant0宠补血。此次只将既有健康底线显式接到023初始与checkpoint，默认保持满血。

`wounded023_growth=True`仅map023、六口袋、非prepared/非recall_only，宠当前HP为真整数且2×HP>maxHP，主人满HP和宠满MP。完整raw/资产、代次、健康历史、真实战斗/结算/召回、3轮/600秒及未知不重发保持。MotionLedger未改，保存桥仍要求原67严格等于最新177，不能用182或后BD掩盖。

原944的19完整proof/6写前/1结算与默认行为逐值不变；实际177 checkpoint、明确synthetic下一完整轮与第二checkpoint、严格未来177完整桥/资产/运动组合通过，600秒起点不重置。六组有限检查中默认flow报告/UI也一致；273相关unit通过。另将真实944→未满血checkpoint的3项回归加入默认unit，2项旧归档回归同时通过，均无新实服结论。

原check01是合成夹具续接实际前缀时错误用len(events)+1产生序号，修为真实life.last_sequence+1后通过；不改实际报告或当前raw。集成后旧公共基线SHA自然变化另记为root安装，不称实服漂移。所有合成链明确标记。[有限证据和原失败](../evidence/t1724-wounded023-growth/)。下一真实普通成长由root独占绑定来源和前像后执行。
