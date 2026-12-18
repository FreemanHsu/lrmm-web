# 普通号移动、跨门与回城

在独立工作树根目录执行离线测试。仅使用仓库发布的 atlas 和合成观测样本。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.walking.test_walking
node --check server/acceptance/client11/walking/observe.js
```

主会话在独立 rc6 标准实例、无活跃登录时执行。仅组不存在时建号。支持 walking 或带正整数后缀的新组，要求只有 A 且从未登录。中断时保留原证据，另核租约，用新组重验。

```sh
.venv/bin/python -B -m server.acceptance.client11.lab rc6 walking 1
.venv/bin/python -B -m server.acceptance.client11.walking.main rc6 walking
```

所有移动和写入均从本机 Chrome 候选网页控件发起。安装和只读核账沿用 Installation、progression.account 和 storage.verify_save。私有文件在程序打印的 var/client11/walking-* 下。不要提交截图、角色、实例或请求号。以 result.json 落盘为整轮结束，另按 work.jsonl、network.jsonl 和各分项文件逐条判读。

- W09–11、13 取 057 的 98,103 受阻点与 96,110 可达点，核悬停绘制颜色、实际点地、服务端状态和拒绝后原地。97,103 到 98,104 须经 97,104 绕过斜角。商店和仓库分别从三格外点击靠近，当前候选可停在 NPC 格上。两处不能外推至所有原服 NPC 的占位规则。
- W14、V04 记录 corner、straight、retarget-stop 和 three-pets 的渲染帧。observe.js 包装页面公开绘制入口，只读参数并转调原函数。无时间、路径、角色和像素改写。按服务端发布网格独立检查邻步、斜边、预告路径，按每格 125 毫秒、预走最多 1.4 格、100 毫秒纠偏复算脚点与镜头居中。20 格参考 2.5 秒，2 至 3.5 秒是本探针在本机上的时序异常筛查阈值。帧缺口会中断逐格主角判定，不补插值。该观测不作性能基线。
- W15、19 复用 desktop.prepare 普通猎取两核和初宠出战。三宠分别选中，单宠受阻、分散、独立归队，主人绕障后核跟随站位。宠物轨迹按页面呈现采样，若 unobserved_edges 非零，仅能核落点与可见区段。切图后按槽复算邻格，再核真实状态。没有框选、多选或编组证据。
- W26、V03 靠近 003 出口时暂扣本页真实停止请求，过门后原样放行，核 STALE_ENTRY、原序号未前进和落点。延迟 003 的 movement.bin，观察旧画布及位置清空、新路线和三宠跟随。载入未完成时经页面使用 431，回 057 后才释放旧资源，核其成功接收且未出现旧图绘制。为避免改变 POST 拦截规则时丢失旧路由，探针只延迟一次原生 fetch 的返回，核真实 GET 200 及副本 65536 字节，放行同一未修改的 Response。此处是受控延迟，不含整机断网。
- W29 对本次使用只放行一次，服务端成功后丢弃回包，核客户端按原号查得相同回执、少一件且对应版本的 item_ledger 仅该实例消失，随后新上下文重登核存档、位置与三宠。查回执与重新下单分开。
- W21 的 opacity.json 记录可淡化物件绘制次数及脚点严格边界复算。仅实际出现 dim 和 restored 的对象可支持进出观察。未覆盖的层叠区域、动画初态、全量出口、跨服、旅行、死亡和复活点仍须单列。
