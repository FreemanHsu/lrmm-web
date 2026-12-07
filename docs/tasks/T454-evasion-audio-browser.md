# T454 原回避术音频实际 Chrome 离线核验

基线 `075a49e`，隔离分支 `codex/t454-evasion-audio`。仅新增 `tests/browser/test_self_evasion_audio_offline.py` 与本文。复用 T447/T449 已有资源及时间证据、T450 正常页面的合成 hydration/网络保护，不重复原版研究，不更改生产实现或旧测试。任务以现有地图中可播放的回避术音频及异常清理为有限闭环，不再为音效追加实服施法。

## 结果与边界

实际 Google Chrome `159.0.8154.58`，正常 `index.html`、原地图 057、生产 `LiveConnection` / dispatcher / `SelfEvasionPresentation`；只有状态及 MP/99/45 三证收据是明确标注的 synthetic。正常声音 checkbox 和 volume 控件启用声音、设置 0.35 / 0.2 音量。原 `audioFactory` 返回真实 `HTMLAudioElement`，仅附加事件监听和原 play promise 的结果记录；未 fake Audio、替换 performance.now/now、冻结时钟或延长原 1025ms 启动资格。

`var/t454-audio-02/report.json` 的四组有限浏览器验证通过：

| 情景 | 实际事件（相对该次合成收据的表现 started） | 结论 |
| --- | --- | --- |
| 正常首次加载 | created 0.2ms；metadata 37.2ms；playing 240.0ms；ended 1725.4ms | 真实原音频正常开始并自然结束；duration 1.394512s 与30749/22050相符 |
| 视觉结束后 | 1107.3ms 时动画已清，音频 currentTime 0.776644s | 已开始的音频可超过1025ms自然播完；重复收据不新建音频 |
| 移动/关闭声音 | playing 13.6ms；正常关闭声音后 pause 96.3ms | 合法合成移动取消姿态但保留音频；音量更新；关闭停止并归零；关闭期间施放、重新启用均不补播 |
| 连接失效/恢复 | playing 17.8ms；连接变化后 pause 32.4ms | 音频停止归零，当前表现清除；恢复终态快照、重复终态事件、prior_session均不重播 |
| 慢静态加载 | 服务端仅延迟本次原WAV响应1350ms；pause 1031.9ms；play-reject AbortError 1032.0ms；metadata 1359.6ms | 原1025ms截止由下次正常渲染tick执行；元数据迟到后仍无playing、currentTime保持0 |

每个真实实例记录 created / loadedmetadata / playing / ended / play-reject / error 及 pause 等事件（未发生的事件不伪造），包含原始 performance 时间、相对施放时间、readyState、currentTime 和最终状态。正常播放没有 error/play-reject；慢加载的 AbortError 是截止后 pause 造成的预期拒绝。四个实例的异常场景是有限的合成离线测试，不代表四次真实游戏施法。

本次没有复现需修复的音频缺陷。T451 的实服100ms单点 audio_playing=false 与本次首次加载直到240ms才开始播放的事实相容，单点本身既不证明失败，也不能据此把实服音频标为通过。本任务仅证明本次实际Chrome的解码/播放生命周期；未人工听音，未验证物理输出设备延迟，未执行原Windows客户端对照；不声称真实MP、实服施放或断线持久化结果。

## 字节、网络与复现

所有受版本控制 web 文件先与完整基线 commit 对照。生成资源只读 fallback `/Users/jun/Repos/lrmm-web/web`，不写主缓存；所有实际静态源、HTTP返回体SHA记录在report并复核源文件运行前后稳定。原音频及pack实际HTTP字节分别为：

- `0088.wav` SHA256 `076a03932244b78d123afdbcc84b1e45890dc8fd2ef3cb9a01005037e1232f93`。
- `evasion-assets.js` SHA256 `8d768d4b2eeb87568fe168e7db8ce3815fea30bddbf74f8c4b335a86059e44d0`。

独立随机127.0.0.1静态端口、request_queue_size=128，仅GET允许类型的静态文件，禁止API/外部请求/WebSocket；fetch/XHR/beacon另有页面保护。通过运行79次静态请求，API请求、合成POST、状态读取、blocked_requests、页面错误均为0。保护范围为该浏览器上下文与静态服务，不称为操作系统级网络审计。浏览器与服务均已关闭。无账号、SQL、游戏连接或共享进程操作。

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_self_evasion_audio_offline.py --baseline 075a49e --output var/t454-audio-reproduce
```

输出要求为当前checkout下全新 `var/t454-audio-*`；每次保存本测试和复用fixture的源码副本及完整report，拒绝覆盖旧记录。可通过 `LRMM_CHROME`、`LRMM_WEB_CACHE` 指定浏览器和只读生成资源位置。测试不生成截图；地图上仍覆盖synthetic标签，避免未来截图把合成状态误当实服。

首轮 `var/t454-audio-01/report.json` 因测试生成的移动事件缺少 generation/motion_revision，被生产守卫正确拒绝而断言失败。只将合成事件补为 generation0/revision1，未修改生产保护；第二轮通过。首轮正常音频已观察到playing 242.3ms和ended1728.3ms。保留失败记录，不伪装首跑全通过。

## 交付与里程碑清理

未入库的必要产物位于本任务树：

- `/Users/jun/.codex/worktrees/t454/lrmm-web/var/t454-audio-01/`：失败首轮report及当时两份测试源码。
- `/Users/jun/.codex/worktrees/t454/lrmm-web/var/t454-audio-02/`：通过report、完整事件时序和两份可复现源码。

本任务不复制原资源，使用root已归档的T447原包与原WAV。提交后停止写入，由root完成集成验收、核对实际集成记录或补丁等价，先归档上述var，再确认没有活跃使用、独有未保存成果和未提交改动后，在最近完整可玩里程碑边界清理本任务worktree/临时分支。不删活跃任务、用户分支、main或主集成分支，不重写历史、不改变main推进或对外推送。
