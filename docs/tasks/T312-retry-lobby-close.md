# T312 — 失败重登的自有选角连接关闭

Root实施，基线cb128af；没有再次登录/选角/游戏动作。T308-01只发送login，attempt21管理服返回0/LoginRejected；自动retry1到22选角。旧driver固定retry0，拒绝认领新epoch并停止，无角色入图。等待期间原manager.recv(90)超时，后续attempt23、24仍只在选角。没有把首次拒绝解释为账号/封禁或确定服务端原因。

Root新增一次性`tools/close_swap_reentry_retry_lobby.py`，固定失败report SHA2fcbacb9…8776，要求本次唯一操作权、epoch=21+retry且retry1..5、前attempt完整login+manager关闭、当前waiting/零Zone/无world、完整旧slot0 hash与专用slot1、无Zone/manager选择或创建发送计数。读token后再读状态核同一selection/retry/完整列表，先记录预算再只发一次带epoch/selection的cancel；无重试。Token仅内存。实际执行前对归档真实lobby及四种身份/状态漂移纯门禁核验通过。

唯一cancel实际针对epoch24/selection7成功，返回200并进入offline25/close24，roles完整login+manager，worldnull、无选择窗口。原工具复用了固定retry0的validate_closed；实际retry仍3，故报告failed。该原报告完整保留，不能当cancel没发或再取消。

Root独立`tools/verify_swap_retry_close.py --observe-only`零POST，只读确认2026-12-07T04:50:42.051745UTC仍offline25/retry3/完整close24/零Zone；读取原奖励journal25，原operation SHA704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43不变。此补充记录证明关闭，不改写原failed，不证明游戏重登或交换存档。累计retry只在Standalone构造初始化，当前logout没有清零；此事实不同于连接仍活跃。

归档：
- `evidence/t308-pet-pocket-swap-reentry-live-01/report.json` SHA2fcbacb9a8501b2fa2188c22fa07de279fcff067c03330594b3dfaa110df8776；工具cb128af/loaded f002a6a，正常入图未发生。
- `evidence/t312-retry-lobby-close/cancel-report-failed-validator.json` SHA8faf63db14a69e25b7340351a9b68297a62537341cd91f8845bea39fa869dfd7；唯一cancel已发，禁止重跑。
- `evidence/t312-retry-lobby-close/closure-observed.json` SHA1d5e0113a1cf304c622fe14d9ffe97ef9893402733f491821cd50d69ca32d685。
- `phase-diagnostics.json`仅筛选19条phase/login_status白名单字段：事件291..391/epoch21..25；无认证包或票据。

当前自有网关PID83716/session46143保持离线，游戏连接已释放。下一步先为明确自有正常关闭后的fresh启动增加有证据的入口，或修复另经论证的会话语义；不把retry改成0、给旧报告换epoch、伪造Zone1或重跑已完成交换。后续成功被动重登/SQL仍待，T310未就绪默认拒绝执行。
