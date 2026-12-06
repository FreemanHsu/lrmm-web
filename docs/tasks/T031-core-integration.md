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
