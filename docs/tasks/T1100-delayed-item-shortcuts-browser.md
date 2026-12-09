# T1100 · 延迟药F入口正常页面离线补充

基线T1096 `8c761e336888e465a0a81537af5d5bcc1a6a6d29`，沿原独占树/分支。只改现`tests/browser/test_quickbar_member_item_offline.py`增加显式`--delayed`和本文，产物独占`var/t1100*`。不改已交adapter、公共sender/HTML/helper/driver栈或主库。T1099公共宠sender末次delay复核由root单独集成；本树已知反例仍保留，不能把正常路径检查称为该缺口已修。

复用offline_page.run_page：随机端口私有静态server、精确同源静态GET白名单、所有/api/其它网络拒绝、初始GUARD禁fetch/XHR/WebSocket/EventSource/sendBeacon、service worker禁用；页面live.post/refresh仅内存合成。禁止实服端口18800/34005、账号、SQL或真实游戏请求。无隔离保证就不运行。finally须确认browser/playwright/server均关闭。

限定4376/MP20/231ms，主人F一次与宠F一次合成；鼠标预览/取消/编辑输入等非F零POST，未知/正remaining跨主人宠拒绝、到期不自动发、新按键才提交，pending/unknown不由间隔解锁，旧流/历史不重发。桌面及窄屏正常页显示留图并目视。原zero-delay模式保持。无需重复药效/原间隔模型的大套测试。

当前独占树只有83个web源文件，生成缓存缺失；系统Python无playwright，主库.venv可只读复用。未自动构建或修改共享缓存，实际Chrome是否可运行待独占静态材料满足。缺缓存属环境限制，不是产品回归。

## 隔离材料与已执行范围

root随后明确授权按主库`var/t1091-deployment01.json`的assets映射，只读复制274项生成缓存至本树web对应路径。实施前逐项拒绝tracked源码、symlink、路径越界或已有不同内容；源/副本bytes和SHA全部核同，源清单前后不变。未构建、未修改主库/共享缓存。清单见`var/t1100/cache-copy.json`。使用只读主库.venv Python与Chrome，运行原offline_page helper；原zero-delay verify内容保持，仅CLI按显式--delayed选择新有限分支。

新模式正常页固定4376、MP20、231ms；全部调用是内存live.post记录/Promise，正常beforePost仍执行，硬限定只允许一次主人use-stat和一次宠use-pet-stat且item4376/source79。不是网关/API HTTP拦截后伪造实服ACK，而是原页面生产UI与sender连接纯内存合成authority；原helper的所有/api网络仍一律拒绝。正常DOM绑定、数字选择、F按下沿、pointer预览/取消、间隔正值/未知、到期不自动发、HTTP先于SSE/迟HTTP、pet确认、新sync与旧epoch、编辑焦点/repeat均有限覆盖。

## 三轮原结果与具体公共欠项

1. `var/t1100-delayed-quick-item-01`：原failed。19功能检查已完成，旧epoch构造误用`__fireEvent`（该helper把outer epoch强制改当前），导致inner旧epoch清掉interval anchor。测试本应直接`live.event`发送outer/inner均旧epoch；修正夹具，不改产品。
2. `var/t1100-delayed-quick-item-02`：原passed，23检查、223个允许静态请求，errors/blocked/forbidden均空，两次合成POST、源码稳定；三张截图已目视。但原宽度断言只核容器，目视发现子select溢出，不能把这轮称为完整窄屏通过。
3. `var/t1100-delayed-quick-item-03`：最终脚本结果**failed**。23功能检查及唯一主人/宠合成请求均完成；新增精确子控件断言失败：430px视口，`pet-stat-item-source` right296.984375正常，`pet-stat-item-target` left29/right442/width413，右溢12px。三张截图有醒目OFFLINE/SYNTHETIC标记，快捷栏窄屏图已重新目视。公共CSS由root处理，本树未修改。

另一个公共文案观察：同一个`use_pet_stat confirmed`合成结果后，宠专门状态正确显示“服务器已确认消耗1件…”，总背包状态误显示“服务器已确认整堆移动。”已报告root，不把错误文案描述为成功用药证明。T1099公共sender末次delay重核仍另由root集成；此正常路径不会覆盖那个回调变化反例，也未在本树修复。

三轮report均记录browser/playwright/server=`closed`、source_hashes_stable=true；未连接18800/34005或任何游戏API，无账号/SQL/实服消费。所有原报告、截图与日志保持，不重写failed/pass。首次执行及最终AST/CLI/diff检查见独占目录；无默认全套或额外实服。

## 交付状态

本交付是可复用的显式`--delayed`正常页面验证分支，**根集成未通过**：需root修T1099最后delay检查、窄屏目标控件及总背包文案后，用同脚本复验。刷新只测生产sync接受合成状态，不声称硬刷新真实HTTP/重连/持久化。无真实84/85/BD、药效增量、231ms原时序、Windows或56项逐一实服结论。

源码/产物SHA见`var/t1100/manifest.json`，缓存副本可据源映射重建，非独有研究材料。任务完成提交后停止，等root顺序审查；不合并推送或删除树/附件。
