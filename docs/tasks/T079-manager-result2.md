# T079 · manager合法结果2兼容
基线77e937d；root整合，T07640锚full-source主复验通过。修复仅接受原已证1/2，4虽客户端继续但当前服务端来源未明仍拒绝；不重用登录键、不增加重试或固定sleep。GameClient manager_login_result仅白名单数值/unknown；login_status固定stage/shape/result，无认证payload或hash。每轮owner绑定回调，旧client不能发布新轮诊断。网页result2提示“登录记录已切换至本次会话”；原systemmessage id2原文“@ 断开连接”，语义提示差异保留，不宣称原文逐字复刻或证明另一用户在线。
待fake完整握手/默认回归和唯一真实登录/正常重登结果码观察。当前HTTP88943仍加载9afa807且离线epoch6，不能把磁盘改动当运行版本；无游戏租约。

主审与回归：默认422Python+全部JS通过、无地图跳过（包含待接线T080独立21测试）；4新完整fake握手+15既有client+10金币/旧callback通过。T083发现正常下线无最终SSE可能残留提示，已在成功下线handler显式清理；真实Chrome离线复现/修复回归通过，API0。原自疗/音效/金钱回归一并通过。当前镜像T081匹配T076，不能据此归因历史T055/T074具体结果码。下一T082独立实服观察。
