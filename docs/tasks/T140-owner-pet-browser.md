# T140 · 离线 Chrome 主人宠物生命周期验收

状态：实际 Chrome 离线验收通过（10项场景、8张截图），仅待主验收；不代表实服通过。生产代码为 root 在 T139 审查后完成3项修订并冻结的工作树，本任务未改生产文件或提交Git。

## 范围与隔离

新增 `tests/browser/test_owner_pet_browser.py`。模块导入不启动服务器或浏览器；入口要求显式 `--output`，输出必须是仓库 `var/` 下尚不存在的新目录，不覆盖证据。只创建专用 `127.0.0.1:0` 静态服务器，断言端口不是 18800；HTTP handler 拒绝 API/POST，Chrome context 路由只允许该 origin 的静态 GET，拒绝其它方法、API、外部请求和全部 WebSocket，禁用 service workers。

使用实际本机 Google Chrome、真实页面 `LiveConnection.sync/event`、root `worldPreview` 的模拟器与真实 GameplayUI DOM。`post` 仅记录合成 `/api/move` 或 `/api/attack` 请求，不执行 HTTP。没有访问既有网关、实服、登录、SQL、凭据或终止未知进程。每次运行 finally 关闭自己的浏览器和服务器，报告保存 cleanup 结果。

历史 `test_skills_browser.snapshot()` 提供非认证 66/68/4A/46 种子；67 fixture 通过真实 PetView 解析取得合法属性结构。宠物容器 generation、名字、初始 active variant=0 和后续 owner 事件均明确合成。原始 origin 保留历史记录，仅表示来源字节，不冒充修改后的当前视图。

## 场景

1. 初始 active slot2 对应 motion slot3；真实 sim 只有该宠物，空 motion1/2 不通过数组位置误匹配。
2. 真实口袋 DOM 按钮从槽0切换槽1；删除当前选择后详情关闭。
3. 合成 BC owner 属性投影改变 HP，精确保持 actor、motion 引用及路线、segment、预算等模拟状态。
4. 合成53立即移除 sim actor、关闭该宠详情、清理战斗/攻击/伤害效果和对应 pending；保留主人 pending，不生成 ACK。
5. 合成8F复用 motion3，建立不同 generation 的新 actor；owner projection 从主人显示位置播种，deadline=null。迟到旧 generation/空槽 update 不改位置或 ACK。
6. 当前 generation 的 update 经真实 applyUpdate 和确定性 advance 移动物体。
7. 真实 `worldPreview.command` 产生明确 actors `[0,3]` 及正确 generation；variant1 时只发 `[0]`，不混淆空槽与数组索引，不使用旧 targets API。
8. 再次真实 sync 从快照重建 sim/DOM/epoch/revision/generation，清除选择、战斗和 pending。
9. 合成6E死亡后，带 status=1/hp=0 的完整 owner 投影及另一宠属性事件不得复活死亡宠物。
10. 真实 DOM 点击共同攻击；player post 等待期间注入同 key 的正常 entity/HP 替换，仍完成当前宠物正确 generation 的攻击请求。

所有截图带固定醒目 `T140 OFFLINE / SYNTHETIC` 标识。报告记录浏览器版本、开始/结束 HEAD 和源文件 SHA-256、步骤、截图、JS/console 错误、请求隔离和清理。

## 执行记录

- `var/t140-owner-pet-browser-01/report.json`：沙箱 bind 返回 EPERM，未启动浏览器或服务器；保留原失败报告。后续用工具授权升级运行专用本地测试。
- 静态导入/seed smoke 已通过，slots=[0,3]、pets=['0:2','1:0','1:1']；未创建网络。

- `var/t140-owner-pet-browser-02/report.json`：实际Chrome运行至当前代移动断言失败。历史67的budget=0，测试未明确赋移动预算，sim正确不移动。属于测试种子问题，后续合成update显式budget=5；没有生产修复，失败证据保留，浏览器/服务器清理成功。
- `var/t140-owner-pet-browser-03/report.json`：全部10场景通过；视觉复查发现部分fixed banner在滚动后尚未进入截图合成帧。后续增加双requestAnimationFrame与overlay定位检查，保留03原始截图。
- **最终证据**：`var/t140-owner-pet-browser-04/report.json`、`visual-review.json`和同目录8张PNG。命令：`.venv/bin/python -B tests/browser/test_owner_pet_browser.py --output var/t140-owner-pet-browser-04`。Chrome **159.0.8154.58**；10项场景全通过；44次本地静态GET；真实API=0、WebSocket=0、被阻止请求=0；pageerror/console error均为空；15份源文件开始/结束SHA-256一致、HEAD一致；browser_closed/server_closed均true。全8张截图均校验顶部OFFLINE标识背景并视觉复核关键画面。
- 实际move stub body为epoch140、actors `[{slot:0,generation:0,target:[130,113]},{slot:3,generation:7,target:[128,113]}]`；variant1只保留前者。实际attack stub依次actor3、actor2/generation7，目标正常HP更新至99未取消后续宠攻击。
- `git diff --check`通过；脚本和本文为本任务仅有的源码/文档写入。未修改生产、其它测试或总文档。

## 证据边界

BC/53/8F/6E 是合成已解析事件的语义标签，不是后端 opcode 解析或真实 SSE 传输验收。刷新是实际 controller sync/hydration，不是 HTTP 刷新、网关重连或真实持久化。正确 status 投影消费测试不能独立证明后端6E归约。没有真实72/75/76、宠物管理写入或游戏 ACK，不据此宣称动态主人宠物实服完成。
