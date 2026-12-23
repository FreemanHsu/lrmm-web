# 11B02　冷启动和热重载旁测

在隔离工作树根，使用已登记的 base2、rc6perf 和各自既有的 perf 组 A。一次只启一个安装，必须无人在线。由主会话在同一台 Mac 上执行，前台保留焦点，不与正式追击、后台或回收诊断并行。建议在同安装的 performance.background 或 performance.retention 成功后执行，它们将 A 停在 050 图层 101 的 (215,30)。若位置有误，本脚本取消选角并停止。不会创建账号或另发移动。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.performance.cachecheck.test_cachecheck
node --check server/acceptance/client11/performance/cachecheck/observe.js

# base2 在运行时
.venv/bin/python -B -m server.acceptance.client11.performance.cachecheck.main base2
# 主会话按既有流程停妥 base2 并切至 rc6perf 后
.venv/bin/python -B -m server.acceptance.client11.performance.cachecheck.main rc6perf
# 使用上两次各自打印的本地私有目录，按主线、候选顺序离线重算
.venv/bin/python -B -m server.acceptance.client11.performance.cachecheck.main --compare "$BASE_CACHE" "$RC_CACHE"
```

- 启动独立有头 Chrome，复用正式采样进程参数和 1366×768 视口，禁用服务工作线程，不拦截请求。进程计时从 launch 调用前开始，记录浏览器启动、导航前及驱动首次确认可用的累计毫秒。该累计值包含自动填表、选角和驱动等待。冷指新进程与空浏览器上下文，宿主磁盘缓存与服务器缓存未清理。
- 两份文档均在页面脚本之前装入旁路观察器。以各自导航起点记录导航、绘制、焦点、选角、地图就绪和真实居中点击。首个前台帧须同步就绪、交互未锁、画布可见、050 三宠、寻路及居中按钮可用。后续核实图层、坐标、在场人数、两个追击目标、画布颜色及可信居中点击。冷启动另列登录界面和选角至可用，两种可用时间的起点不同，不能直接当作缓存节约量。
- 同一页原样 reload 一次，不清缓存，不重新登录、选角。核对恢复快照、角色、入图代次，核地图脚本、地面和物件图集、通行网格。首页与 65536 字节通行网格按 no-store 核传输。其余按资源时序列每次 transferSize、decodedBodySize、deliveryType。零传输且有解码体才记为缓存迹象，重新验证产生的非零传输另列。无零传输时给出 review，不签缓存命中。检查所有焦点警告和非预期重订阅。
- 每轮新建私有 cachecheck-* 目录。meta.json 记录主机名摘要、Chrome、屏幕与脚本摘要。cold.json、hot.json 和画布 PNG 留原始证据，calls.json 仅含阶段、方法、路径类别和时间。退出后核界面清空、凭据框及会话 Cookie 清空、库租约清零与账面总量未变，再写 closed.json。仅分析通过才写 result.json。错误目录保留，不用于比较。两次同机、同版 Chrome、同配置、同规则和同脚本方可比较。旁测不计入正式六轮、跨图与净时，不设新性能阈值。
