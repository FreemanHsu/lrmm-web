# T031 核心拾取网关集成（主agent）
基线e7c7f67；纯模块T028主agent审阅后改进初始stats与历史67的合法差异处理。
目前：kind1 ground返回resource/variant非item/count；所有70提供epoch内递增generation。/api/core/pickup严格expected/id/完整口袋/活着/停止移动战斗/距离≤1/容量，沿库存ID表与唯一资产意图。裸ID81一次；新67候选+自己87双证确认；86唯一请求归属拒绝；超时/冲突/91未知口袋变化重登不重发。pet/pet_snapshot事件供UI；所有原宠完整record保留。
普通拾取改全局唯一pending，发送有3秒界限和epoch/client捕获；2秒无确认重同步而非直接解锁继续发下一次（86无ID）。他人87/71/可见性消失若与普通pending碰撞，也重同步防旧86误归新核心。
主agent独占gateway/gameplay.py,standalone.py,web/live-connection.js及集成测试；T030独占gameplay-ui/index/newUItest；T029静态保存和掉率研究。无当前角色操作租约，网关70814仍681af67且offline；未重启为开发中代码。
离线test_core_session12通过，纯26+快照12通过；完整默认/独立review/UI仍进行。无新自然核心样本，绝不标实服完成。
主agent临时只读控制台租约：网关须offline，查询本角色u_hench_1(id1/hero0)持久slot/resource/serial与s_monster四种、s_zone112；依据T029 .frm+ELF。不给agent控制台权，不改DB/概率/资产，不登录游戏；结束正常退出控制台。
现服只读控制台完成并退出，租约释放：u_hench_1六行slot/resource与T026快照一致，serial十进制字符串保存到t031-core-before-sql.json；372/373/374 core_rate0、419=324，112刷怪启用。未读运行内存倍率，不能给实际掉率或保证样本；无DB写入、无游戏连接。
离线Chrome第一次合成UI替身缺camera使地图绘制报undefined.x，已修测试替身，生产代码未改以掩盖；等待复跑。默认184Python+JS通过（新增核心15integration+26pure），之后仅加refresh与HTTP错误标记JS回归，已单独通过。T030明确拒绝误标unconfirmed会本地永久锁的问题主agent发现并由agent修复，网络不明现在刷新快照不重发。
离线Chrome复跑通过：20只读槽、67权威新增、单87不报成功、HTML字面名字、phase失效；无游戏连接。T032独立审查无剩余阻断，41核心+12快照+额外8检查及3JS通过；没有真实随机样本。新测试替身修正记录保留。完整默认184Python+全部JS通过，资源未改，历史33资源检查不冒充本轮重跑。
T033现服配置仅白名单CORE_RATE核对两个进程均100、event.cfg未返回（不作运行倍率证明）；候选短SELECT57→860，111无正值，112→419/420，均324。长多查询初次失败/后报1045，短同凭据查询成功；原因不能确定为密码或服务变更，未输出原控制台。已有自有残留shell在唯一租约下显式logout-owned-console清理，已读到login提示。控制台租约释放。

自然样本租约启用：主agent独占arlen1707，前态111/(133,87)正常offline、原六宠serial已归档、3704×986。安全停止自有旧70814，准备启动27a79ff。tests/browser/test_core_live.py限150次确认击杀/900秒战斗采样（入图/移动另有界），只419/420普通攻击，低血量停止，无药水/既有宠物管理/经济消耗；只取本轮新出现且匹配击杀的核心。结束正常下线，不取得样本则partial。无其它角色执行者。

真实自然样本完成（27a79ff，HTTP72780）：8次确认击杀后419在112/(53,188)掉落kind1/id48/variant1，generation59。取消选择未发81；再次明确拾取发送一次813000，事件顺序pending→真实67口袋1:3→自己3:22的87→confirmed。已有6宠变7，正常自有断线恢复及下线重登后保留新槽，重入无81重发，网页无JS错误。
只读SQL完成并退出：原6个serial/槽/种类逐行不变，新1个serial对应position1/slot3/resource419；30条背包+装备匹配且相对前态数量/槽不变。3704槽18×986。当前正常offline112/(53,188)，7宠。自然样本租约释放；T036只编写下一个partial67恢复探针，无执行权限。
证据t031-core-live.json/png、core-packet.json（完整真实record，非认证）、after-sql/inventory-sql/save-comparison。未验证真实86归属拒绝、满20、partial67边界或所有掉落类型；这些保留待验，不把一个随机样本当完整宠物循环。
