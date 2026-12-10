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

`analyze.py`只读已过滤NDJSON与root生成的独立plan JSON，不导入bridge或网络模块。plan精确键：`a`/`b`实际Zone connection_id、`a_exit_at_ms`正常退出点击host monotonic毫秒、`w1_pets`、`timer_clocks`、`online_intervals`。`w1_pets`为键"0"/"1"/"2"到W1实际完整world.pets活动row（完整view字段加origin/hash）；调用现origin_bytes验真，固定current storage0/slot0..2/resource543/2035/2034。原origin可以仍为召唤前pocket67，不能改地址造包；装备时长前像取当前row equipment_durations，不取origin旧值。

root必须提供有原件可追踪的`timer_clocks={start:{utc,monotonic_ms},end:{utc,monotonic_ms}}`，start早于W1三个当前duration产生的实际8F（可用本次W1入图前真实采样），end晚于B全部尾部关闭；同host单调时间与UTC差≤1秒，两者跨度均正值≤900秒，所有日志时标在内。`online_intervals`为2..4条有source说明的实际有序不重叠`{start,end,source}` UTC在线包络，包含W1有效前像采样、A及B，不能将未知离线间隙自动当在线。复用原interval_budget的每区间ceil+1量化，online上界≤904、wall≤901；不是任意输入seconds，也不把量化秒称精确耗时。start覆盖实际8F、区间来源/连接归属仍由root原证审核。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 var/t1414/analyze.py NEW_JOURNAL ROOT_ACTUAL_PLAN_JSON
```

脚本复用现pet_entry、parse_pet_control、PetView，独立核日志/连接关闭、帧序/长度/正文计数、三完整67与identity对应，保留每条BC/BD/67原序和14stats/synergy；BC在67前仍标identity_known_at_event=false，不追写其原归属。每个连接恰三目标identity且无替换，当前完整view非生命字段及装备slots/items与新原67逐项匹配，源完整120B仅地址0/1、stats62..89、entry时值96..99、synergy100和三已核duration字节可不同，其余原字节严格。

时长调用冻结T1413 `_duration`原AST函数（只执行函数定义，不导入整个guard模块），完整源SHA2ba23e0c46e150508ac3d730f265ead7b8d212376009610d55abc5428ac474dc存独占副本并逐次校验。仅543固定三3709允许正数、不增加、W1当前view→A→B单调且累计降幅不超过原在线包络；其它宠/装备所有duration全值必须不变。不静默忽略duration、不伪造bytes；每槽前后值、原67时间/序号与预算输出timer_evidence。root无真实时间/来源或未知装备/过期/增值/超界则未决停止。W1→native非生命字段变化也不借timer放行。

MP门只在A退出点击前、身份已确认且resource2035/2034中，当前MP严格高于同连接此前BC实际观测的最低maxMP才记录；不硬设712/750等阈值。A退出后尾BC/BD仍全部纳入最后值，不把较早高值当最终值。B逐列首BC（可先67）、首67和最后完整stats，供root判断。没有门输出no_discriminating_natural_sample；未知/解析/身份/时间/关闭失败输出unresolved_stop，不自动修输入或请求实服。脚本只完成有限native结构检查，root仍须核真实UI342、时间预算、身份唯一权和W1/W2/W3全资产；summary.authentication_verified始终false。TX全部opaque，不能推断B2有无/主动保存或保存ACK。

check_synthetic.py以真实observer+frame/parser生成明确合成A/B，不开stream/socket；6项首轮通过，后加正文/字节/identity总数闭合仍6项通过；最后追加W1真实pocket67源绑定而不造active67反例，7项通过。涵盖首BC先67、500→520本次门/新B500、无门、异常关闭、缺身份、未知事件/非白名单payload拒绝。synthetic-result不是实际Windows证据。源码、合同与产物SHA见SHA256.json；不改公共代码。完成停止。

## 根审后有限补交

root指出原稿仅raw无法代表W1召唤后duration，且strict duration会误阻真实自然递减。已保留analyze-before-timer.py/README-before-timer.md/check-before-timer.py及原1–3轮日志；最后以实际完整W1 view+origin和真实时界接口修正，未修改公共源。check-04/check-05共10项通过：真实observer及冻结_duration下origin120/current100→A90→B85；错误current槽、用80前像造成实际时长增加、未知装备和超900/漂移时钟均停止，原gate/异常close/身份缺失/未知记录反例保留。仅离线synthetic，没有实际采集结论。此版本取代原严格timer草稿，不扩大T1411操作范围。
