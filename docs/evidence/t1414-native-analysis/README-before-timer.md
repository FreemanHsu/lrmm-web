# T1414 · 被动采集启动/结束准备

仅离线准备，未启动进程/监听、连接、Windows UI或服务，未读取凭据/执行SQL。本目录不是实际采样。依据T1411和已归档T1410合同；root负责fresh授权/账号唯一权、W0/W1全部资产和三宠身份、原客户端正常登录/342退出、W2/W3及完整计时预算。

## root精确启动入口（本任务未执行）

在 `/Users/jun/Repos/lrmm-web` 使用root已验证的同一Python解释器，仅运行：

```sh
umask 077
PYTHONDONTWRITEBYTECODE=1 python3 gateway/bridge.py --observe-vitals /Users/jun/Repos/lrmm-web/var/t1411-native01/native.ndjson
```

目录须由root预先创建；文件必须不存在。`CaptureJournal`以O_CREAT|O_EXCL|O_WRONLY、0600新建，绝不预先touch、不覆盖旧失败文件；若该名存在，另选全新编号而非删除。仅此显式选项走`native_capture.run_capture`；不能裸跑bridge.py（旧模式会另启HTTP/注入能力）。不需账号参数、密码、system.dat、SSH命令或新配置。Python只导入settings定义，没有调用local_config/account；现被动代码不加载认证资料。启动的stdout固定就绪信息可保留到独占0600外层日志，不记录认证画面。

固定映射：host bridge101/192.168.134.1监听22005→127.0.0.1:34005，21286→33286，20167→33167，20168→33168；仅允许peer192.168.134.128。前两口Login/Manager完全opaque，后两口每连接独立NativeVitalsObserver。`host-network01.json`的`p4465/cssh`是历史SSH进程PID，不是SSH端口4465。原loopback转发由root fresh核仍存在/自有；不重启、不抢端口、不另建SSH/防火墙路径，不把旧PID当当前事实。host18800已有网页服务无需被动模式占用。

root启动前fresh核：W1网页正常退出并完整关闭/释放；私有接口/guest匹配，四host监听口为空，四loopback属于预期既有转发；原Large EXE哈希/原客户端未运行、guest没有其它同账号连接；唯一租约和源SHA冻结；新日志权限/所在目录及时间UTC↔monotonic关联记录。已存在采集/未知listener不替代或结束。先capture就绪再启动原Windows A，不能中途挂接。64总连接/16活跃、16MiB日志、4096正文/1MiB白名单正文/20000帧上限保持；观察失败仅停记录，不能当游戏自动停止。

## 正常关闭与审计

A先形成T1411本次MP门，正常342退出≤30秒，自行结束与全部相关connection_id的relay_closed确认后才B。A自然等待≤120秒，B观察≤30秒，B也正常342退出。任何grace_timeout/forced_cancel/掉线/额外Zone/记录失败均未决，不追加登录追结果。先等A/B各正常关闭，**最后**才root对自己capture执行一次Ctrl-C结束监听并取得capture_stopped。先Ctrl-C会取消活跃relay，不能用它制造正常退出。

`native_passive_relay.relay_streams`默认grace3秒/close2秒；CLI没有超时覆盖参数，不临时扩大。每条接受的连接须唯一relay_closed、termination=both_eof、normal_transport_close=true、forced_cancel=false，两direction eof=true/stop=eof、client/server close和wait_closed均ok；Zone还须observer complete/early_anchor、双finished/零residual、recording无停止/失败。最后capture_stopped journal_failure=null、observation_failures/connection_errors/connections_cancelled/listener_close_failures/listener_wait_failures全0，connections=connections_completed。部分行/最终摘要缺失即未决；日志不承诺fsync或保存ACK。

## 离线分析入口

`analyze.py`只读已过滤NDJSON与root生成的独立plan JSON，不导入bridge或网络模块。plan精确键：`a`/`b`是root实际选定的Zone connection_id（真整数、不同）；`a_exit_at_ms`是A正常退出点击前root安全时标（同一host monotonic毫秒）；`w1_records`为键"0"/"1"/"2"对应W1三个已确认召唤源的真实完整120B origin record_hex，由root逐只确认后映射到实际active槽。源可能仍是fresh口袋67，允许该真实storage/slot与active地址不同；不是旧845未重新核同记录，不能把转换view编码伪67。此处不生成假实际plan。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 var/t1414/analyze.py NEW_JOURNAL ROOT_ACTUAL_PLAN_JSON
```

脚本复用现pet_entry、parse_pet_control、PetView，独立核日志/连接关闭、帧序/长度/正文计数、三完整67与identity对应，保留每条BC/BD/67原序和14stats/synergy；BC在67前仍标identity_known_at_event=false，不追写其原归属。每个连接必须恰三目标identity且无替换。与W1完整120B比较只单列已确认口袋→活动地址0/1、stats62..89、既有entry时值96..99和synergy100，**其它全部字节严格**；装备duration若变化也保守停止，由root用已审timer来源单独核，脚本没有自造timer容差。不读record_hash当永久身份，不仅按resource匹配三只543。

MP门只在A退出点击前、身份已确认且resource2035/2034中，当前MP严格高于同连接此前BC实际观测的最低maxMP才记录；不硬设712/750等阈值。A退出后尾BC/BD仍全部纳入最后值，不把较早高值当最终值。B逐列首BC（可先67）、首67和最后完整stats，供root判断。没有门输出no_discriminating_natural_sample；未知/解析/身份/时间/关闭失败输出unresolved_stop，不自动修输入或请求实服。脚本只完成有限native结构检查，root仍须核真实UI342、时间预算、身份唯一权和W1/W2/W3全资产；summary.authentication_verified始终false。TX全部opaque，不能推断B2有无/主动保存或保存ACK。

check_synthetic.py以真实observer+frame/parser生成明确合成A/B，不开stream/socket；6项首轮通过，后加正文/字节/identity总数闭合仍6项通过；最后追加W1真实pocket67源绑定而不造active67反例，7项通过。涵盖首BC先67、500→520本次门/新B500、无门、异常关闭、缺身份、未知事件/非白名单payload拒绝。synthetic-result不是实际Windows证据。源码、合同与产物SHA见SHA256.json；不改公共代码。完成停止。
