# T661 · 合成执行的离线真实浏览器验收准备

状态：脚本已准备；agent 未启动 Chrome、HTTP、游戏连接或任何实服操作。浏览器场景必须由 root 运行后才可判定通过。基线 `48de125`；只新增本任务文档及 `tests/browser/test_pet_synthesis_execution_offline.py`，不改生产模块或既有测试。主库后续仅 aria-label 文案变化不影响 ID 选择器。

复用 T342 `test_pet_revive_payment_offline.py` 的 main 字节码，通过 `types.FunctionType` 使用**独立 globals**绑定本任务 SETUP/scenarios/文件路径，不修改导入模块。复用原静态随机 loopback 服务、浏览器/服务器双层 API 封锁、init 禁用 fetch/XHR/WebSocket/beacon/真实 EventSource、Chrome 版本与静态源 SHA256、截图和 finally 清理。保留正常 index、WorldPlayer、LiveConnection、实际 DOM/UI/事件分发，只替内存 transport；mock post 仍调用生产 beforePost 共享互斥。继承的 T342 标识仅为内部夹具名称，页面横幅明确标记 `OFFLINE / SYNTHETIC · T661 · NO ACTUAL GAME`。

为避免复制、改造已有安全 runner，输出路径沿用 runner 要求的前缀，并加 T661 后缀：`var/t342-pet-revive-browser-t661-*`。路径须全新、位于**当前 checkout 自己的 var**。共享已构建缓存只读，通过 `LRMM_WEB_ROOT` 指定；不生成或改写缓存/manifest。

## root 可复制 CLI

从集成后的 checkout 执行；`python3` 需已有 Playwright，Chrome 默认 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`。仅 root 运行以下命令，必要时将 Python 换成已配置的解释器：

```sh
LRMM_WEB_ROOT=/Users/jun/Repos/lrmm-web/web PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_pet_synthesis_execution_offline.py --output var/t342-pet-revive-browser-t661-01
```

若失败，保留原 failed 报告、截图；后续用全新 `-02` 路径。脚本不连接既有网关、不读凭据/配置/SQL。runner 绑定随机 `127.0.0.1` 静态端口且拒绝18800；只接受同源 GET 静态文件，API/其它方法/外部 URL 均拦截。service worker 被阻止；不是操作系统级全进程网络审计。

## 五个可操作场景

1. 正常面板打开，完整 synthetic 44 投影显示第2阶经验13、费用3210/金币5000；实际预览与取消按钮可点击，取消零 POST。
2. 实际确认双击只产生一条严格 execute 请求，完整双源/费用/profile 绑定，背包/商店/宠物共享锁及生产 beforePost 生效。执行 pending 时关闭服务只产生 close 请求，服务隐藏后执行锁仍在，零重发。
3. 通过生产 LiveConnection 分发明确 synthetic `confirmed/success` 和 `confirmed/failure` 回执；界面区分成功与随机失败，金币/宠物/物品/技巧不由 UI 改写，迟到 HTTP 错误不推翻终态。
4. 未知传输只读同步一次得到 unconfirmed 且继续锁定；prior_session 只读。新 epoch、旧 stream、迟到 HTTP 及带 prior_session 的回执均不能确认当前请求，不补发。
5. 390×844 窄屏页面无横向溢出，确认/取消实际可见、横向范围内且实际点击，最终 synthetic 成功截图。

报告记录 5 个场景结果、6 条内存 POST（5 execute + 1 close）、内存事件、一次状态读取/刷新、所有 HTTP promise 已结算、forbidden 记录、实际 Chrome 版本、7 张截图/hash、实际加载静态源/hash及稳定性、浏览器/静态服务清理结果。任一异常保留失败报告；不是对既有36组JS的重新实现。

## 已完成检查与未验边界

agent 已通过 Python AST、完整组合 SETUP 的 `node --check`、导入不启动浏览器的保护检查、独立 globals 不污染 T342 的检查，以及 `git diff --check`。未运行36组JS回归，复用 root 已通过证据；未运行真实 Chrome，因此 DOM 可操作性与场景最终状态仍待 root。

所有快照、44数组、C2候选、异性双源、费用/profile和成功/失败回执均明确 synthetic；来源宠物 record_hex 是夹具，不能当真实原包。测试不证明配方、概率、A0/A3、服务端资产验证/消费、实际技巧成长、断线游戏恢复或保存。真实资产变化由另一个真实验证任务完成。

root 验收和集成后，按里程碑规则先归档必要 var 报告/截图/可复现材料并核对补丁集成，再清理本任务工作树/临时分支；当前 agent 交付后停工，无活跃进程。

## root实际Chrome与修复
024132f→1d3250c。第一次Chrome159.0.8154.58失败（evidence/t661-synthesis-execution-browser-failed-01），实际确认单POST后兄弟inventory/shop/pet面板busy未锁；已有beforePost安全拦截不受影响。root536c0c4补齐9个兄弟UI的合成busy门禁，保留原失败；13个相关JS专项及默认全部JS/缓存段exit0。第二次5场景/7图全部通过，正常Chrome与静态服务均关闭，107源（36冻结Git+71manifest缓存）逐项核对，root目视桌面closed-pending与390px预览通过。evidence/t661-synthesis-execution-browser-02及t661-root-verification-02.json。没有游戏连接或资产改动，不是实服经济成功/失败验证。
