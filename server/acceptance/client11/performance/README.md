# 11B02　050 追击与后台核验

仅在本轮隔离树使用已登记的本机安装。先由主会话按 lab.py 复核包、进程、库身份与零活跃租约。使用本轮 perf 组两名模板 0、Lv40、出战三宠的合成角色，起点为 050 (215,30)。不要在自然号上执行。每轮记录在新建的私有目录 `var/client11/perf-*`，不得提交身份、存档和原始网络记录。

## 追击

主端用真实有头 Chrome。启动参数 `--enable-features=ThrottleMainFrameTo60Hz` 仅影响这一进程，显示器设置保持原样。每个 requestAnimationFrame 都采样；不抽帧。需要实际观察到约 16.7 ms 的前台节奏。固定 1366×768 CSS 像素，核对每轮记录的版本、缩放、视口和设备。双人场景中 B 在独立无头 Chrome 以正常网页控件产生同屏人物和三宠负载。仅 A 提交前台帧时。

由主会话从本轮安装的 perf 凭据向子进程环境注入 S1_USER_A、S1_PASS_A，双人时另加 B。启动后清理这些环境变量。先执行短测，正式轮去掉 `--smoke`。命令示例只含安装名、场景、轮号。

```sh
.venv/bin/python -B -m server.acceptance.client11.performance.run base solo 1 --smoke
.venv/bin/python -B -m server.acceptance.client11.performance.run base solo 1
.venv/bin/python -B -m server.acceptance.client11.performance.run base pair 1
```

逐包跑单人和双人各三轮，轮号 1–3，每轮均新建干净上下文。主线对照安装名为 base，候选使用 lab.PINS 中另一个已核验的新安装名。普通网页每秒交替选择人龙 41 和恶灵 77，点击「靠近」。两者分别巡逻于 (205,34)、(205,40) 附近。只计合法追击移动，未点击普攻、未签收战斗结算。战斗、攻击音与击杀结果另验。每轮目标 603 秒，实际连续就绪时间须达到 600 秒。后台、断流、切图、加载和热身独立统计。每轮跨图 050→066→050 三趟，断流两次。另记录 CDP 下视觉视口 1.25、1.5 倍的变化，与操作系统和浏览器原生缩放分列。

## 采集与复核

- samples.jsonl 保留逐帧间隔、可信点击至第二帧、资源传输、长任务、可用帧、事件和 CDP 进程指标。network.jsonl 记录请求路径、状态、未结束请求数与 SSE 数量，不写请求体。仅能据此检查 HTTP 在途队列与流数量，不能直接读取浏览器内部任务队列。
- 就绪帧间隔 p95 上限 33.4 ms，可信操作到第二帧 p95 上限 100 ms。以最近秩计算分位数。任何前台间隔超过一秒都应查原始帧、长任务和网络日志并复跑。每轮单列堆、DOM、监听器首末值和分布，持续增长仍需复核。
- 切图就绪由画布切换到隐藏开始，至地图、代次、按钮和页面重新可用的首个前台帧。另计从点击寻路到到达后的首帧，后者包含步行。手工核位率指追击阶段主动点「本图寻路」或「回到自己」次数除以靠近次数，排除测试前回到起点。自动重连和额外移动另查。候选跨图 p95 和核位率各不高于主线 120%，主线核位率为零时单列新增原因。
- run.json 中 issues 逐项解释。closed.json 仅在角色退出、安装复核和零租约后写入。离线重算命令为 `.venv/bin/python -B -m server.acceptance.client11.performance.report 轮次目录`。比较用 `.venv/bin/python -B -m server.acceptance.client11.performance.compare rc6perf --baseline 六个主线目录 --current 六个候选目录`。仅比较 base2 与 rc6perf 固定位置样本。要求每版 6 个独立完整轮次、脚本摘要相同、同机同版本。正式或相对告警返回 2，后台独立复核。脚本结果不替代异常复核。

## 真后台

Playwright 默认焦点覆盖可能使同一窗口换标签后 document.hidden 仍为 false。失焦和可见性事件分别落表。出现此情形，需要独立原生短测。短测关闭其临时 Chrome 进程，调试只走匿名管道，不打开调试端口。由 lab.py 核对本轮安装，取 perf 组 A 的私有凭据，单独执行，不要与前台基准同时运行。

```sh
.venv/bin/python -B -m server.acceptance.client11.performance.background base
```

另用候选名复跑。检查 visible→hidden→visible 三次采样、同窗、同一角色与单次登录，前台先靠近，切回后通过坐标控件走回原位并保存下线。原始结果保存在 `var/client11/visibility-*`。真实隐藏只签该短测的实际结果。

## 同一版本连续采样

用 `.venv/bin/python -B -m server.acceptance.client11.performance.series base` 离线检查已有轮次。候选传实际安装名。另加 `--run-missing` 时每个缺失轮号只跑一次，不能并行。标准与 run.py、observe.js、report.py 摘要保持原样。仅跳过明确标为短测的样本和有失焦或隐藏记录且只有该类中断的轮次。保留原始目录，出现其他异常、未收尾或同轮重复合格则停止复核。后台没有观察到隐藏或失焦的记录保持原判，由 background 单列验证。

## 多显示器环境

本机同时连接 144 Hz 显示器时，未指定位置的窗口实测可出现 13.9 毫秒中位数，不满足预定的 60 Hz。使用 `performance.series base2 --fixed-window --run-missing` 和 `performance.series rc6perf --fixed-window --run-missing` 各取全新六轮。仅增加 Chrome 启动参数 `--window-position=100,100`，不改系统显示设置或采样、统计脚本。实际是否达到 60 Hz 仍由每次原始帧判定。每完成一轮核对告警，刷新率不符即停止后续采样。复算时仍带 `--fixed-window`，两种启动参数的样本必须分开，旧轮仍核完整性并打印告警。必须同一配置完成两组六轮，并逐轮复核所有异常。

固定位置组还由外层进程在开始前、约每五秒及正常结束时读取 macOS 锁定标记。只保存时间、状态与轮次目录名到私有 console.json。状态不明或锁定时不启动下一轮，中途锁定让当前轮正常保存退出，整轮不采纳。窗口不足 600 秒、时钟倒退、两次检查相隔超过十秒也不采纳。逐帧焦点与可见性仍单独核验，轮询无法排除间隔内短暂锁屏。

## 堆增长定位

四次回收诊断有告警时，先按同样步骤在单独进程做 16 次往返。与原四次分开，原始目录均保留。16 次版本的汇总和比较也需使用相同的 ROUNDS 值。另做 32 次浏览器堆分类观测，默认使用新建的无头 Chrome，仅用于定位内存。两边均由主会话先核身份，各在自己的服务运行期间执行。把下面的 base2 换为 rc6perf 可在候选执行。

```sh
.venv/bin/python -B -c 'from server.acceptance.client11.performance import retention,console; assert console.sample()=="open"; retention.ROUNDS=16; retention.main()' base2
.venv/bin/python -B -m server.acceptance.client11.performance.heap_profile base2
```

在 1、4、8、16、24、32 次切图返回和重连后各取一份分组统计。最后静置再取一次。沿用正常网页按钮、活动租约检查、回到 050 同格与三宠校验。浏览器快照只在内存中按类别合并，不保留字符串、引用边、对象 ID 或调用栈。私有目录的 categories.json 中 counts 是节点个数，shallow_bytes 是该类别的节点自身字节之和，metrics 是拍照前双回收后的页面指标，resources 是资源计时缓冲区条目数。必须同时核对 meta.json、登录与移动回执、closed.json。每次快照都会扰动回收和编译，同一对象可由不同种类节点共同表示。不能用各类合计推导 JS 堆、进程总内存或直接证明某个对象泄漏。不能将该诊断算作前台、后台或四次回收的验收数据。

延长实验分别在全新进程使用以下参数，安装名按实际独立实例填写。扩展类别只影响原生与对象分类，其他未命名节点归入其类型。比较时只在同一行命令对应的主线、候选之间比较。每条命令使用全新私有目录，原 32 次记录保留。

```sh
.venv/bin/python -B -c 'from server.acceptance.client11.performance import heap_profile as hp; hp.STOPS+=(48,64,80,96); hp.main()' base2
.venv/bin/python -B -c 'from server.acceptance.client11.performance import heap_profile as hp; hp.STOPS=(1,4,8,16,32,48,64,96,128,160,192,224,256); hp.CLASSES=hp.CLASSES.union("InternalNode PerformanceEntry PerformanceLongTaskTiming PerformanceLongAnimationFrameTiming PerformanceEventTiming PerformanceNavigationTiming PerformanceScriptTiming PerformanceObserver PerformanceServerTiming PerformanceMark PerformanceMeasure PerformancePaintTiming PerformanceTiming ResourceTimingInfo ResourceResponse ResourceRequest XMLHttpRequest EventListener EventTarget Event MessageEvent Request Response Text HTMLScriptElement HTMLDivElement Node DOMTokenList CSSStyleDeclaration DOMRect ImageData ScriptPromiseResolver CanvasRenderingContext2D MutationObserver URL Window DocumentFragment ArrayBufferData".split()); hp.main()' base2
.venv/bin/python -B -m server.acceptance.client11.performance.resource_lifetime base2
```

resource_lifetime 单独做 80 次往返和重连，按预设关键词汇总原生对象。第 80 次检查后只清理本页 Performance 时间线中的资源计时，保留 HTTP 缓存，静置 60 秒后刷新本页并验证原登录仍可用。新的文档重新安装测量观察器。只作释放对照。memory.tsv 中的 code_bytes 与 other_native_bytes 由堆分类实验产生，后者为未单列的原生分组，256 次时单列项目更多。resource_bytes 只在释放对照中统计。无对应计量的字段填短横线。

## 浏览器升级

固定位置相同但 Chrome 的完整版本变化时，分别复算。例为 `performance.series base2 --fixed-window --chrome-version 159.0.8154.113`，新采样在末尾加 `--run-missing`。候选换为 rc6perf。实际命令使用前述 Python 模块前缀。旧版传 159.0.8154.112 离线复算，不降级系统浏览器。

调度器新增采样默认读取已安装应用的版本，开始前和每次启动前核对。记录选择使用浏览器实际报告的版本。其他版本仍复核清单、脚本、统计、关闭状态与中断，另列其告警，不填补当前版本的轮号。同版本同轮不得重复入组。跨组比较仍核两边每版六次，不改变 run.py、report.py 或 observe.js。

## rc7perf 与 Chrome .113

保留 rc6perf 命令和原始证据。新组先确认两套独立安装已登记并分别具备 perf 角色。按前述规程一次只启动一个服务，每次采集前确认零租约、屏幕解锁。固定位置组按实际完整版本单列，禁止混用 .112 与 .113。分别在对应服务运行期间执行以下采集。

```sh
P=server.acceptance.client11.performance
.venv/bin/python -B -m "$P.series" base2 --fixed-window --chrome-version 159.0.8154.113 --run-missing
.venv/bin/python -B -m "$P.series" rc7perf --fixed-window --chrome-version 159.0.8154.113 --run-missing
```

分别将两次输出的六个有效目录存为 BASE、RC 数组。离线执行以下核验。traceaudit 未传 --candidate 时仍按 rc6perf 读取 --current。

```sh
.venv/bin/python -B -m "$P.compare" rc7perf --baseline "${BASE[@]}" --current "${RC[@]}"
.venv/bin/python -B -m "$P.traceaudit" base2 "${BASE[@]}" --candidate rc7perf --current "${RC[@]}"
.venv/bin/python -B -m "$P.traceaudit.table" rc7perf "${RC[@]}"
```

冷暖缓存保留原 cachecheck.main 文件和旧入口。新入口按 [缓存规程](cachecheck/README.md) 串行采集，分别用 `-m "$P.cachecheck" base2` 和 `-m "$P.cachecheck" rc7perf`，再以 `-m "$P.cachecheck" --candidate rc7perf --compare "$BASE_CACHE" "$RC_CACHE"` 离线比较。后台、回收、heap_profile 和 resource_lifetime 同样接受 rc7perf，按原规程独立采集。
