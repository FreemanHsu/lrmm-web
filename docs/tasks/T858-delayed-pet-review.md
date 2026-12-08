# T858 · 延时宠药有限独立审查

结论：**本次限定范围未发现需要修复的具体缺陷；公共接线可继续进入 root 的有限实际流程验收。** 这不是全功能、实服或保存验收。只读审查 HEAD `7b2a3155a07cd76cb4b6f14bb9afed044b660f96` 加 root 冻结中的 T856 公共工作树；逐文件 SHA256 在 `var/t858/manifest.json`。未改生产或共享记录、未提交、未联网、未启动浏览器/网关或操作真实资产。

## 审查范围与结论依据

已读 CURRENT、CONTRACTS 开头 T854–T856、T853 范围记录及 T854/T855/T856 交接。审查 provider/纯模型、pet session、共享 delay session、submit_economic/Connection 实际写锁、正常 GameplayUI/world-player/PetStatItemUI 及相关有限专项；没有重新研究原配置或反汇编。

- **固定56与旧规则**：`pet_stat_consumables.py` 明确枚举新56，未知 ID 不继承以后 provider 扩展；新族从 T849 可信 provider 克隆，保留属性/增量/延迟/配置原证，新增宠物证据与 `live_pet_use_verified:false`。旧10分支及 profile ID 保持，收据从 operation 冻结 profile 生成。源完整八字段、目标自有活动槽0..2/代际/资源、status0 与宠自身上限、双证与 RX 水位未放宽。原始目标规则复用 T853，不以人物 target3 投影替代原 SCT 目标规则。
- **共用门禁贯穿真实发送**：`use_pet_stat_inventory()` 在旧请求查询、完整源宠及共享状态检查后调用既有 `prepare_stat_item_delay()`；`pet_stat_item_writable()` 在原前像重核上增加 `stat_delay_writable()`。`submit_economic()` 的写前 mark 与 finally 两处均覆盖 `(StatItemUse, PetStatItemUse)`；`Connection.send()` 在同一个 write lock 下先 guard，之后到 `writer.write` 无 await。未新增宠计时表、未二次 init。按 owner 保存的同一 gate 同 ID 跨主人/宠/源槽共享，20项总容量及严格 `elapsed > delay` 沿原实现；旧10仍保持既有兼容语义，不宣称本批解决其原 Windows tick 边界。
- **主人、代际、异常与资产不明**：写前还检查 epoch/client/world/zone/entry、owner_pet_context、所选 character/主人身份、完整冻结资产及当前目标。finally 使用 operation 捕获的原 gate，不因换主人把延迟登记给新主人。只有可能实际发送才保留/延长 reservation；异常走既有 unconfirmed/reconcile，延迟到期本身不能确认资产或释放不明意图。实际85与当前生命周期 BD 才可补双证；67/68/BC、死亡、代际失效保持不明，不用恢复补旧 ACK。
- **UI 真正共用状态**：world-player 注入的回调直接调用 `window.gameplay.consumableDelayRemaining(profile)`，GameplayUI 唯一 anchor 支持人物和宠物两新 profile。正常 sync 和事件分发均先 GameplayUI 后 PetStatItemUI。后者没有解析/写入另一份间隔表，缺失/null/非法/抛错回调均关闭新族确认；confirm 在 paint 后再次读取。单本地 timer 只重绘，归零不 POST、不释放 pending/unknown。当前能力与历史收据验证分离，延时历史可只读显示；旧 epoch/stream/迟到 HTTP 不能覆盖已知结果。

## 复用验证与新增 probe

已核读 root 产物：`var/t856-shared-session-01.log` 为5项 real Connection 合成专项通过，`var/t856-pet-regression-01.log` 为67项宠物专项通过；`var/t856-delayed-pet-browser-02/report.json` 为17项正常页面合成 Chrome 检查通过（明确 synthetic、无实服消费）。核读新7组 JS 与旧会话测试的断言和夹具，没有重复运行这些专项或默认全回归；默认回归结果由 root 记录。

只补当前新接线的两个 owner-switch 切点，`var/t858/probe.py` 复用既有 synthetic entry/内存 writer/真实 Connection lock，未开 socket。夹具临时文件也限定在 `var/t858`。命令：

```sh
TMPDIR=/Users/jun/Repos/lrmm-web/var/t858 python3 -B var/t858/probe.py
```

结果：**2 tests / 0.040s / OK**，完整输出 `var/t858/probe.log`。

1. 延时宠用药等待实际 write lock 时执行真实 phase invalidation，再替换 owner/epoch：零发送、旧收据 unconfirmed、原/新 gate 均无 reservation，新世界没有旧操作。
2. 延时宠请求写出后，在 drain 中执行同样 owner/epoch 替换再抛 OSError：仅一帧，finally 原 gate 重新得到232ms等待，新 gate 为空，原操作 unconfirmed，新世界无旧收据，不 abort 新上下文。

probe 的新 owner 建立是显式合成，只测 guard/finally 所有权；手动置 ready 不代表真实完整重新入图通过。没有把脚本断言当成服务端、存档或现实消费证据。此次没有 probe 失败或为通过修改生产/期望。

## 明确未验与停止

本次未做新延时宠物真实 HP/MP 使用、拒绝、未决切点、召回、恢复/重登、保存或 Windows；固定56不是逐 ID 实样。T747/T751 宠 HP/自然回复恢复回退继续保留。原计时表多到期项压缩/满表 Windows 边界沿既有欠项，不新增无证结论。T857/root 可继续预定代表流程，无须把本审查作为新审批节点。

唯一新增文件为本记录及 `var/t858/{probe.py,probe.log,manifest.json}`。后三者是独有复现材料，root 里程碑归档前应保留；无独立工作树/分支、无后台任务或外部操作权。交付后停止，不延伸实服或额外研究。
