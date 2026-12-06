# T083 · manager 登录兼容独立审查

2026-12-07；基线 `4bdf922a08bd72b62f3e36590c021dd5d8605aac` 加 root 未提交 T079。只读审查生产代码及研究；本任务仅写此报告，不提交。未联网、SQL、游戏登录、进程控制、缓存构建、读取真实配置/凭据或修改其他文件。

## 结论

发现一项低影响网页提示缺陷，root 已修复且本任务独立复查通过；无尚未修复的发现。manager 结果 1/2 的正常握手、严格形状拒绝、白名单投影和旧轮诊断归属未发现本次改动引入的功能缺陷。29 项隔离单测通过；这不是实服验收，也不能解释 T055/T074 未采到结果码的历史失败。

### F1 / P3：成功下线可能残留结果 2 的“本次会话”提示

状态：已修复、独立隔离复查 PASS。以下保留修复前的原因和复现。

- 位置：`web/world-player.js:110`，相关 `:58`、`:88` 和 `web/live-connection.js:84`。
- 触发：当前登录结果为 2、提示已显示，用户点击“退出并下线”；`POST /api/logout` 成功，但浏览器尚未处理离线 SSE。
- 原因：提示在 `hydrateLive` 设置，只在收到非 online phase 时清空。成功下线 handler 清 session-status 等视图，却不清 login-notice。`disconnect()` 在 HTTP 完成后立即 `close()`，既不等待离线 SSE，也不主动投递本地 offline phase；关闭流同时递增 generation，所以随后才处理的旧 SSE 也不能依赖。
- 结果：游戏会话已成功下线、页面已显示“已退出在线预览并释放独立游戏会话”，仍残留“登录记录已切换至本次会话。”。仅提示生命周期问题，不会重复登录或发送资产操作。
- 建议：成功下线 handler 显式清空 login-notice，或令成功 `disconnect()` 发出统一本地 offline phase；失败下线不可伪装已完成。
- 已复现：用 Node vm 加载实际 LiveConnection 和实际 onclick，替身 HTTP 成功且不递送 SSE，断言下线成功后旧提示仍在；无浏览器/网络。

修复前可在仓库根目录复现（只读；修复后应将最后一条提示断言的期望值改为 `''`）：

```sh
node <<'JS'
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const nodes=new Map();const el=id=>{if(!nodes.has(id))nodes.set(id,{textContent:'',disabled:false});return nodes.get(id)};
const sandbox={window:{},performance:{now:()=>0},fetch:async()=>({ok:true,json:async()=>({})}),clearTimeout};vm.createContext(sandbox);
vm.runInContext(fs.readFileSync('web/live-connection.js','utf8'),sandbox);
const live=new sandbox.window.LiveConnection(()=>{},()=>{},()=>{},()=>{});live.mode='standalone';
el('login-notice').textContent='登录记录已切换至本次会话。';
const source=fs.readFileSync('web/world-player.js','utf8');
const start=source.indexOf("el('live-disconnect').onclick=async()=>");
const end=source.indexOf("\nel('live-fault').onclick",start);
Object.assign(sandbox,{el,live,healContext:{},healSnapshotTerminal:null,selfHeal:{reset(){}},liveUI(){},liveWorld:{},nav:{setNpcBlocks(){}},paused:true,reset(){},networkStatus(){}});
vm.runInContext(source.slice(start,end),sandbox);
(async()=>{await el('live-disconnect').onclick();assert.equal(live.ready,false);assert.equal(el('session-status').textContent,'');assert.equal(el('login-notice').textContent,'登录记录已切换至本次会话。');console.log('REPRO: result-2 notice survives successful logout without offline SSE');})().catch(e=>{console.error(e);process.exitCode=1});
JS
```

## 已核对的兼容和诊断边界

- `gateway/client.py:87–97`：opcode0 必须恰好 2 字节，1/2 各继续既有 02 请求与选角/入图流程。0、3、4、101..111、代表性未知值拒绝；畸形 opcode0 不解释第二字节。与 T076 的原客户端分支及 manager LS 成功闭环一致，未把原客户端存在但服务端来源未证的 4 一并接受。
- `gateway/client.py:54–57,89–95`：连接开始清历史 result；公开诊断只有固定 stage/shape 及白名单数值、unknown 或 null，没有认证报文、身份、票据、原始异常或 hash。无新 sleep、重试次数扩张或同键重放逻辑。
- `gateway/standalone.py:83–90`：login_status 与 packet 都通过每轮独立默认参数 owner 绑定；旧 client 在下一轮不能发新 epoch 的诊断。现有 retry 回归实际触发第二轮后验证这一点。快照 result 从当前 client 读取，不读取历史 client。
- `web/world-player.js:58,88`：提示来自当前就绪快照，result1 清空、result2 使用已声明的语义文案；非 online phase 清空。`LiveConnection.sync` 的 generation/revision 检查约束异步 hydration。登录诊断事件本身不在前端事件分派白名单内，因而页面只在就绪快照显示结果2，而不是握手瞬间；目前任务未承诺瞬间提示，未将其计为缺陷。
- T076 原提示确为 `@ 断开连接`；网页语义提示已在 T079 说明差异，不声称另一用户一定在线。没有据此追猜其他服务端版本。

## 复验结果

- `test_client_manager_login` 4 项 + `test_client_selfheal` 15 项 + `test_gold_state` 10 项，共 29 项 PASS。通过 `python3 -B`、`PYTHONDONTWRITEBYTECODE=1` 运行；额外 Python audit hook 禁止 socket connect/bind/DNS、子进程、真实 config.local.json 读取及非临时目录文件写入。桥日志已由测试 patch 到 TemporaryDirectory。
- `PYTHONDONTWRITEBYTECODE=1 python3 -B tools/research_login_manager_rejection.py` PASS，archive-only 的 260 个合成投影检查；本轮未执行 full-source，源锚检查数为 0，不能把归档自检称为再次原二进制验证。
- 上述 Node 复现 PASS（即确认存在提示残留）。没有运行 `tests/browser/test_manager_login_live.py`，它需要主 agent 实服操作权。
- F1 后续：root 在成功下线 handler 中显式清空 login-notice。本任务独立重跑上述实际函数隔离脚本，将最后一条提示断言改为 `''`，PASS；修复后 `web/world-player.js` SHA-256 为 `11287bbfbb1f31b9b9f27eac6508c17516037ab5d065a17c1ff3dd178e3cf472`。root 另报告实际 Chrome 离线成功下线替身无 phase 场景通过，以及默认 422 Python + 全部 JS 通过；这些是主 agent 的验证，不计入本任务亲自运行的 29 项。

## 未验证边界

- 当前部署是否加载 T079、运行 Login/Manager ELF 与 T076 镜像一致性由主/T081 核验，本任务未采样。
- 真实 result2 登录/正常重登、历史拒绝实际结果码、网络/远端队列时序、所有六次重试端到端新取身份未实测。
- 重复 opcode0、无认证结果先到角色列表、空帧/无关 opcode 的异常服务器顺序未新增验证；相关循环结构是既有实现，本任务未将其推断成此次兼容改动回归。
- 当前结构化 stage 只覆盖 manager_auth 响应；角色不存在、选角拒绝仍是既有异常类/phase 诊断，不声称实现 T076 中建议的全部阶段细分或单调耗时字段。
- 页面发现是实际函数的隔离执行，不等价于完整 Chrome 中 SSE/HTTP 竞争的实测；没有测试原 Windows 模态提示或其他浏览器。

## 审查时工作树 SHA-256

| 文件 | SHA-256 |
| --- | --- |
| gateway/client.py | 612a02f516ee0684a48f46ea1e0a6cc2b808d73947f085ac0fcd426865eb8ab9 |
| gateway/standalone.py | f906b89ff2b3eb55d7ebfc7b6223adc47a989182203698d37aef4f9bc67b0d15 |
| web/world-player.js | 351b30d1b54363605bd1d1fca6e43880734d45368a60621da2052a38bab6f404 |
| web/live-connection.js | eb1fc3d79696dc83ebf94d4ae85fffb9c0254a51dc219a80fe8a4961b7d8f6e1 |
| web/index.html | 1fff0f34bb81e1781b03d3acecef75230c58145eff864e468731901cebe65662 |
| tests/unit/test_client_manager_login.py | 46f9d7b7f2d6ec3d3c1613d2539a25fa16135170d2cad0416ae766f46b6a8ea8 |
| tests/unit/test_gold_state.py | a857096cf9e1fdfb9085842cee07a72b66f53e77a769921f85724c2182650cda |
