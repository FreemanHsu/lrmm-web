# T1003 · 抢夺术当前移动怪候选请求

基线52a23e83；root公共代码集成。T975已证原客户端选择/发送链不拒移动怪，服务器读取执行时current核距离/地图/射线；T991静止怪是首批工程范围。本批只将5扩为“按当前收到位置尝试一次，服务器最终判定”，不声称报告C/T保证执行时8格，不开放主人移动5。

## 接口

kind4每个新6A/B/C entry_generation初始化motion_revision=0；合法78及6E即递增，同值/ABA也递增，缺失/坏值转None、越JS安全整型拒绝，不饱和复用。只是本地接收修订，不能观察服务器AI queued或在途78。其它实体不加字段；其它技能冻结整个entity时收到重复运动也会更保守撤销。

5 HTTP仍target={key,resource,entry_generation}；expected现在精确{skill,level,mp,target_motion_revision}，旧缺revision请求拒绝。主人必须当前权威C=T；当前怪存活、合法C/有则合法T、deadline不得缺T、reportedC<=8。HTTP前像revision和最终write guard同当前核，收到新运动使预览/排队写失效；发送后只锁身份代次，后续运动不抹去三证收据。receipt/原98不增加revision，99/HP/MP确认逻辑不变，不本地推坐标、不自动追击/重发。

## 证据与原停止

actual01 fresh629角色已到但实体空，零业务offline630；补最多20秒只读等实体。actual02/632当前目标接近一次到35,176，resync633因宠HP+10和两宠MP750→731停止；actual03/635一次接近至35,168、resync636同类守卫停止，offline637。三次均零5/经济，原报告、资产差异/lease保留evidence/t1003-root；无实际5验收。没有放宽跨entry宠守卫，不能称HP/MP保存已修。

原session01仅旧“移动怪拒绝”断言失败；合同更新后保留主人移动拒绝并新增当前怪允许/同值78/ABA/旧HTTP/坏revision/越界/后续运动保持收据。driver01发现范围替换误改旧choose文案，已恢复原helper AST，原失败保留。一次离线Chrome因输出前缀不符在启动前拒绝，随后用既有合法独占前缀通过。

20 session、27UI组、18 driver、298相关后端与80区域/实体代次检查通过；这些部分有导入夹具重复，不合称唯一测试总数。正常Chrome16入口/12原表现通过，禁止游戏API。技能5 UI此前被web/*忽略、未入Git；本批显式白名单并纳入提交，恢复新checkout可复现性。页面脚本交付巡检另发现旧area-damage生成包未列根assets-manifest，单列后续修正，不改其内容/行为。完整默认仍复用T995各阶段结果，不冒充本版全回归。

## actual04真实距离拒绝

新网关56223/56222加载e96d1c36，offline638后fresh639正常I/F1预览取消零POST，唯一5lv7/原98计数及99结果3。主人MP915保持、无HP同步，四次保护资产通过，正常offline640并释放。当前reportedC40,165/T47,164、主人35,168，服务端距离拒绝与“报告C不保证执行current”边界一致，未自动重发。证据evidence/t995-snatcher-actual04；未成功5、未刷新/独立保存验收。下一有限驱动只筛选reported C/T均<=8候选，仍不声称几何保证；不是服务器规则改变。
