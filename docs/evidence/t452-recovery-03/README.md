# T452 修复后真实回避术恢复主验

source cdb3f5dd7fd563490415ac41692d799bc3a7b551，root独占专用1707120702，无浏览器Probe复用生产Bridge/API/收包器。初始epoch97选角前ProtocolError自动恢复，epoch98完整入图MP4、66含旧效果；只被动等服务器45结束和MP到7（不等待满MP）。唯一新请求a32f41ef-2777-496f-9e5b-ed18532f6d27，一次98。

生产BD绝对MP7→0后，mp_observed=true而99与45证据均false，receive seq31；在本次生产应用后abort+raise阻断后续缓冲帧解析/应用。不能声称后包未到网络。epoch99自动同角色入图，完整66当前效果1、MP0；旧请求始终unconfirmed/prior_session，success/effect位仍false，没有被新66补确认。3.2秒后当前45已结束、MP2，旧收据不变且无重发。正常close99完整三连接、offline100。最终105×2/152×1，两个预算均通过。

五个完整所选投影除MP外与T451前态一致，GP9000/SP1、skill1/lv1/allocated4、12背包、6宠不变；旧两角色完整02相符。root重核230源、其中170跟踪文件与源提交匹配、60生成资源hash绑定；report/cut/events原字节已核，T458独审通过。

原01MP增长冲突失败、02零施放前置失败保留。此次只有准备阶段和恢复后真实MP增长，发送后至扣费没有增长插入；该交错修复仍以原服语义与离线测试支撑，不冒充本次命中。没有SQL、崩溃耐久、浏览器恢复或原Windows对照声明。可重复只读核验：`python3 -B tools/verify_self_evasion_recovery_evidence.py`。不能重复上述请求。
