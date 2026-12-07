# T576 普通拾取完整页面离线 Chrome driver

基线 `6236d7090e5e7e30857d7dd7d767e8eabe9d026f`，工作树 `/Users/jun/.codex/worktrees/t576/lrmm-web`，分支 `codex/t576-ordinary-pickup-browser`。独占新增本报告、`tests/browser/test_ordinary_pickup_browser.py`、`tests/unit/test_ordinary_pickup_browser_driver.py`。复用 T568 的整体静态页/路由/指纹/关闭结构，源码自包含，没有导入历史 driver；未修改生产、公共配置、registry 或缓存。

## 有限交付

正常完整 `web/index.html`，原生 `LiveConnection.get/post` 与 fetch、生产自动接近/导航/动画和 `LiveConnection.event → world-player → GameplayUI` 接线保留。所有拾取由正常列表选择、拾取/取消按钮触发，不直接调用 `ui.pickup`。合成快照在正常现成057地图动态选出有限可行两格路径；两次严格合成 `/api/move` 与 update 经过现有移动呈现，第一次较远位置证明不足，第二次附近权威 cell/target 才允许发拾取。未重写导航、位置、移动或 UI 方法来制造到达。

八组场景：选择/取消零POST；自动接近后一次UUID与完整expected POST并先85；本人87先；同槽同item/count代次替换零拾取；明确rejected；未知HTTP结果原生refresh恰好一次GET不重发；真实document reload后生产 `{original_epoch, prior_session, operation}` envelope只供核对；390px列表/拾取/取消可达。两种85/87顺序都在每个提示事件后检查仍pending，只有独立 `inventory_operation confirmed` 才显示取得。新快照含物品也不升级旧unconfirmed。

预计总计7个严格合成API（2移动POST、4拾取POST、1状态GET），8组检查，11张唯一名称截图，失败另存 `failure.png`。截图库拒绝已存在或已登记文件名，避免T569首次预览被覆盖。每个截图都包含显著 `OFFLINE / SYNTHETIC / NO ACTUAL GAME` banner。正常生产文字可能仍使用“服务器”一词，其数据来源由此标识和报告明确限定。

所有状态、位置、掉落、85/87含义的事件和收据均合成，不是新实服观察。EventSource只合成生命周期，事件显式注入生产分发入口，不是SSE线包、81/85/87包解析、实际网关归因或持久化证明；不宣称真实移动、随机自然掉落、资产保存或实服普通拾取已验收。

## root执行

先集成到主库再由唯一root执行。worktree缺缓存不是回归，`LRMM_WEB_ROOT`可指向主库现成web只读；不构建、不复制配置。生产web变更时先审查并选择包含它的基线，不跳过指纹检查。

```sh
cd /Users/jun/Repos/lrmm-web
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.unit.test_ordinary_pickup_browser_driver -v
LRMM_WEB_ROOT=/Users/jun/Repos/lrmm-web/web python3 tests/browser/test_ordinary_pickup_browser.py --baseline 6236d7090e5e7e30857d7dd7d767e8eabe9d026f --output var/t576-ordinary-pickup-browser-01
```

需要既有Playwright和Chrome；可用 `LRMM_CHROME` 指定可执行文件，默认macOS标准Chrome。输出必须是不存在的直属 `var/t576-ordinary-pickup-browser-*`。预检在建立socket/Chrome前核对tracked web与Git基线；随机127.0.0.1静态端口不得18800，服务器只读静态文件。浏览器API绝不forward：只有显式排定路径/方法/完整body能fulfill；未知路径、重发UUID、装饰URL、外源及WebSocket/XHR/beacon阻断并判失败。180秒/1024总请求/10 API上限，单次有限流程，不登录游戏、不调用真实API或SQL。finally关闭自有Chrome/staticserver，不干预其他服务。浏览器路由防护不声称OS级网络审计。

报告包含driver副本、生产基线、源文件和实际静态响应SHA256、稳定性复核、浏览器版本、请求/合成事件/检查、阻断/错误记录、开始结束时间、移动前后cell、reload历史envelope、截图指纹及清理状态。root须目视截图后判视觉验收；exit0不能替代目视，也不等于实服验收。

## 本子任务验证和清理

5项纯unittest通过（0.007s）：导入与源预检无网络/浏览器；路由预算和API防漏；完整expected/UUID/禁止重发；新目录/唯一截图拒覆写；生产history真实外层形状。GUARD/SETUP内嵌JS通过 `node --check`。没有运行Chrome、静态服务、真实API、SQL、游戏或修改配置/缓存，实际浏览器结果待root。

只有上述三份版本化材料；没有独有必要var产物。提交后子任务停工。每里程碑由root核停工、集成补丁等价、验收和无未保存成果，归档其后实际生成的报告/截图后清理该工作树与临时分支；保留main、主集成分支、用户分支和活跃成果，不推送或重写历史。
