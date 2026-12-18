# 11B02 前台追击离线复核

在本轮独立树根目录运行。不启动浏览器或服务，不连接数据库，不读取凭据。单测自造内存样本。实测仅接受主会话显式传入的完整非短测轮次目录，读取 meta、closed、run、samples、network 五份文件，固定位置组加查 console.json 的锁定状态。结果写到标准输出。不要提交原日志或把私有目录发到外部。

```sh
python3 -B -m unittest server.acceptance.client11.performance.traceaudit.test_traceaudit
python3 -B -m server.acceptance.client11.performance.traceaudit base2 "$ONE_ROUND"
python3 -B -m server.acceptance.client11.performance.traceaudit rc6perf "$RC_ROUND"
# BASE 与 RC 分别为 series 选中的六个目录构成的 shell 数组
python3 -B -m server.acceptance.client11.performance.traceaudit base2 "${BASE[@]}" --current "${RC[@]}"
```

按安装名和包摘要区分 base2、rc6perf，检查采样脚本、Chrome、启动参数、系统和屏幕一致。沿用 report.summary 和 assess，六轮齐时复用 compare.collect，两组六轮一起输入才比较切图与核位率。逐轮输出 formal_issues、review、separate，组间输出 relative_issues。诊断或正式告警退出 2，文件不完整或身份不符则停止。仅分列的焦点、隐藏告警须另查 background。单轮退出 0 不能替代整组验收。正式指标以冻结脚本为准。

- 以浏览器时间戳分段，扣掉阶段边界帧，失焦、隐藏、同步中、加载中、超过一秒的间隔和时钟不连续都会打断连续计时。核每秒映射至 050 同一代次及三宠人数，实际换格、两目标交替、可信靠近点击、命令数和移动回包。超过两秒未采样或未点击、超过五秒未换格、全程至多两格仅作排查提示，未提高原验收门槛。手工核位只统计 path-go、center，不能代表人的主观需求。
- 切图查六次可信点击、可操作时间、代次与失焦区间。click_to_usable_ms 包含步行，正式采用隐藏至可用的 usable_ms。网络按最后一次 travel 和两个 recovered 记号分段，核 SSE、打开后成功状态读取、无多余移动与游戏请求、一进一出和队列清空。check_ms 包括原脚本固定 200 ms 等待。预期断网期间可有状态、配置或旧 SSE 请求失败。页面与网络时钟不同，按各自顺序核对。
- 只观测主端。B 的动作依赖驱动本身，不能据此证明对端帧率。缺操作号和消息体时无法判定服务端幂等。HTTP 在途数与事件流数量不等于浏览器内部队列。连续上升须结合 retention 回收复核，另核 cachecheck 的缓存、主机及规则摘要。

## 逐轮表

```sh
.venv/bin/python -B -m server.acceptance.client11.performance.traceaudit.table base2 "${BASE[@]}" > "$PRIVATE/base2.tsv"
.venv/bin/python -B -m server.acceptance.client11.performance.traceaudit.table rc6perf "${RC[@]}" > "$PRIVATE/rc6perf.tsv"
```

每次六轮，单人和双人各 1–3。支持另传 base 复核旧版。错误码 1 不输出表，2 表示未达标、待复核或仅供历史参考。0 只表示固定位置的六轮无前台告警，后台、回收、冷暖加载与两包相对指标另核。run_id 取目录名 SHA-256 的前 16 位，configuration 对相同平台、浏览器、参数、视口、屏幕和采集代码做摘要。时间以毫秒记，比例为小数。chase_ 只记追击段，all_ 包含前后诊断。HTTP 事件峰值与采样瞬时值分列。重连检查含 200 毫秒固定等待。
