# T773 · 技能11群体昏迷机制有限调查

新增功能覆盖队列：现有4单目标昏迷和8火球已可操作，不再以低风险重复视觉验证占全部主线。确认当前1707技能11（先核确实群体昏迷，不以名字假定）的一次实际可玩机制所需原入口/选择目标或地点/角色条件/MP与CD、98请求及99/9A/45结果多目标归属。基线a8442cb；root正在本树实现419 action4，不依赖未提交生产。

必读CURRENT/CONTRACTS技能部分，T734/T737/T739/T742现单目标研究和gateway/monster_stun*及skill_cast.py、skill_packet_capture.py。优先复用原函数/完整自己技能历史与服务器资料，只追11相关分支；按需核原客户端与服务端当前版本源hash。若原机制不是群体昏迷据实纠正任务，不偷换协议。不靠改98或伪造等级/GM取样。

只拥有本任务、docs/research/t773-area-stun-mechanism.md、必要tools/research_area_stun.py及var/t773-research。主库共享，不改公共生产、配置、缓存、凭据、原目录，不git提交；禁止实服/API/SQL/Chrome/进程/递归代理。工具不能唯一依赖/tmp，用已有持久路径或显式源目录参数。root唯一实际操作权。

交付有限可实施契约、原hash/锚点、原条件与拒绝/结果归属不明处、最小新增公共状态/API建议和下一实际样本需求。保留未决问题，不先写大通用框架，不扩全技能。足够支持实施即停，待root审与分派实现。

## 有限交付 · 2026-12-09

已收束至可实施契约，见`docs/research/t773-area-stun-mechanism.md`；复核工具`tools/research_area_stun.py`默认读取持久`var/research-sources`，支持显式源路径。25组源码窗口/两条静态行已核hash，归档`var/t773-research/source-contract.json`，SHA256 `4ff6fc739cba8f03b3d06d5a8889c3c2d6713551b3da2d179acb3c7a156d10f7`，唯一专属var须root验收归档后再清。

固定11/lv1：110MP/中心距4/targetRange4/4500ms/共享6000ms。98仍角色→kind4中心单请求；成功走MP+95（12+6N），不等99/9A。95总result1与每行1/14分离；value与重复result已初始化但value不公开、不当伤害。空列表仍可已扣费/已处理；行1不携带效果槽实际覆盖bool。root已决定只投影11服务器成功指示/独立45结束，不加active_skills11或本地计时。当前20字段由root完成查询相等，无需再查询。首次真实95/逐目标(11,4)结束/恢复仍由root后续验收；未做生产、实服或git提交，本代理停止研究待审。

root已持久源独立重跑，230998B/source SHA完全一致，归档evidence/t773-area-stun-source.json；当前20字段只读配置也匹配，T774公共契约冻结，开始T775/T776实现。未新实服施放。
