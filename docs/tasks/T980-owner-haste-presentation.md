# T980 · 29lv2 急行术有限原表现

基线 eb1ea6d1；独立分支 codex/t980-owner-haste-presentation。仅新增 builder、表现模块、对应 Python/JS 测试及本文五文件。T977 证据由 root 独立归档；本树复制其 report/source/probe/checks 供验证，不纳入本提交。未修改公共 AN parser、index、world-player、资产清单或共享缓存。

## 原资源与构建

固定 profile `owner29lv2-spl301-ef257-ef557-double-v1`，source SHA256 `721a512e095c75c08982aee682c0305f2e9d5d2ea45e43edcfb98e823bd8fdd4`。九个原输入逐个核 SHA，包括原 PE、skillinfo/Sound、spl300/301、ef257.ina、ef557.an、hg000.ina、0238.wav。核对完整 INA、原槽和别名、action3 及 PCM 摘要；spl300 仅作为等级映射输入，不开放 lv1。

ef557.an 固定 1,264,542 字节和34帧。builder 在完整源 SHA 门之后按原 marked 头与 payload 边界拆单帧，每次调用现有 decoder(max_frames=1)。逐帧检查原绝对边界、payload/解码摘要及元数据，检查最终 EOF 与400,376像素总量；共享 decoder 的26帧上限保持不变。只输出启用 layer0 的稀疏像素；关闭层原始残值保留在证据/manifest，不参与绘制。

本次输出仅在 `var/t980/pack`，未提交或公开分发：

|文件|字节|SHA256|
|---|---:|---|
|owner-haste-assets.js|5643082|6fe29fdd407bb6c3b62e68e44cdd9e7ebb0dcb4d812bcc826115096a4fbf37b2|
|0238.wav|305064|a93982d7a4b3691daa35aa29f602ac7ee188790c843ceb7d5bace11f6e60411a|
|manifest.json|262031|3b4a30cd5204bd994f393fbe96d3e733e40463053cc26b5136ded6b293940be2|

新目录构建命令：`python3 -B tools/build_owner_haste_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t980/pack`。已存在目录拒绝覆盖；输出拒绝源重叠和直接 symlink。默认 JS 测试只读本树 `var/t980/pack/owner-haste-assets.js`，不依赖旧共享缓存。

## 表现与接线合同

导出 `OwnerHastePresentation`，资源全局 `OWNER_HASTE_ASSETS`，默认音频路径 `owner-haste/0238.wav`。使用既有 `observe(op,context,binding)`、`reset`、`retainActor`、`step25ms`、`casterPose`、`drawAfterBody`、音量/静音及 destroy 接口，由 root 在公共页面接线。

observe 仅收 self_effect/29/lv2/self/confirmed/result1、当前 epoch、MP/99/45 三证与 expected cost70/effect14。拒绝显式 HTTP/history/snapshot/prior_session/66 来源；当前完整效果槽必须仍有29/14，与世界绑定同一对象。当前协议 operation 无必需 source 字段，因此调用者必须在当前 live SSE 的 skill_operation 入口调用；HTTP响应、快照或恢复不得进入 observe。reset 消费已有 terminal，可信 terminal 在检查 actor/效果槽前即记忆，缺绑定或已结束后迟到不可补播；同上下文重置保留去重，最多256请求后拒绝新增。

只支持 type0 当前装备 avatar 的 action3（20步50/25ms交替，总750ms），pose朝向0但不改权威 actor 朝向。移动、死亡和非idle动作仅取消pose。同代45结束不删除有限粒子或已开始声音；粒子结束也不修改45状态。两份粒子各有timer/step/completed/removed；显式25ms推进，tick65 frame32，66归frame0并completed，67删除，不强制显示frame33。render不推进计时，在正常角色本体后逐份调用marked读改写，第二份读取第一份结果，保留原溢出/最终uint16截断。

每实例独立请求238，总两次；声音开关和音量受控。迟到播放截止使用PCM实际 `76255*1000/44100 = 1729.1383219954648ms`，不采用28的800ms。已经播放的声音自然结束；离开、换图、epoch/stream/actor替换取消旧表现和迟到音频。

## 验证

- `python3 -B -m unittest discover -s tests/unit -p test_owner_haste_assets.py -v`：5/5通过，覆盖九源pin、完整INA/槽、逐帧摘要/边界/EOF/总量、单帧decoder调用及原cap34拒绝、PCM和隔离输出清单。
- `node --test tests/js/test_owner_haste_presentation.js`：13/13通过，覆盖严格收据、双实例/音请求、双marked混合、65/66/67、750ms pose、45分离、history/66/重复/迟到终态、绑定/代际更换、精确音频截止、静音和销毁。
- 原样复用28测试结构时有一个负例仍写known_absent13，首次JS12/13；改为已核effect14后13/13。产品代码无需修补以适应该失败。

未运行账号、网络、SQL、配置、Chrome、实服施法或服务进程管理。尚未声明正常网页接线、浏览器实听或Windows同tick相位已验证。有限表现不授予移动预算，不提供本地加速，也不推断常驻状态装饰。
