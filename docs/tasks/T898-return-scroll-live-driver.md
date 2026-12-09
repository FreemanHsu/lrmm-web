# T898 · 单次回城卷轴正常页验证驱动

root委派短期agent，只离线实现，不持有任何实服/浏览器/API/SQL/进程操作权。当前共同基线48b803ee；root主工作树公共接线未提交，不依赖其实现细节，接口见CONTRACTS顶端T895及已提交T896/T897。

所有权仅新tests/browser/test_return_scroll_live.py、新tests/unit/test_return_scroll_live_driver.py及本记录。可在t894既有停止树从共同基线单独分支实施，先由root准备；不改共享工具/生产/总记录。必读live_owned_session.py、test_dye_item_live.py、test_pet_heal_live.py的complete/writes、test_area_stun_live.py资产函数，及T895契约/原证。复用OwnedSession，不复制服务/凭据/登录控制。

目标root opt-in一次真实普通8593：专用slot2/name1707120702，fresh完整存活/六口袋宠无活动宠/无装备，无战斗/移动/未决，源槽1当前普通8593，count取fresh不依历史99。正常背包选/预览/取消零POST，然后一次确认完整八字段与epoch；顶层return_scroll_operation按rid等待终态，跨epoch正常B0允许，不假设目的地057或源85一定出现。实际确认要求原请求/新entry完整/源减1及B0，记录source85与normal_entry_inventory区别。raw只用capture已脱敏文件，区分zone收发。完整资产比较容许地图/位置/entity身份及自然HPMP，禁止吞掉其它物品/GP/宠记录等差异；普通无计时专用角色可严格非目标完整相等。结果未知停止不再次消费、不假造成功。确认后仅一次resync/正常退出/重登验证源后态与完整非目标资产、无84重发，最终正常下线。最后所选SQL由root另行。

复用既有共享页面route单次授权、sourcehash、snapshot/shot/raw/report/cleanup；raw捕获从run前offset至finally，记录失败原报告。--execute --gateway-pid --output全显式；禁止自己启动浏览器实测或服务、读取配置/凭据、联网。--self-check或unit只纯函数/合成包检查，不写测试镜像生产实现。提交后报告测试/边界，待root审查，不能称实服通过。


## 2026-12-09 有限离线交付（待root审查）

实际独立基线 `a9bf88fe`，工作树 `/Users/jun/.codex/worktrees/t898/lrmm-web`，分支 `codex/t898-return-scroll-live-driver`。仅新增两份范围内驱动/单测及本记录；未触及主库或共享生产文件。首次写入因默认沙箱不含独立树而拒绝，随后仅对该授权树写入/纯测申请沙箱升级并获准；没有读配置或启动外部操作。

驱动复用 `OwnedSession` 的同源单次route授权、八字段fresh期望、源码hash、快照/截图/正常退出。固定自有slot2/name1707120702、现slot1普通8593，仅数量来自fresh；六口袋宠/无活动宠、完整存活静止/无战斗、无装备或计时资产。正常背包预览取消零POST/游戏命令，然后一次确认，不指定地图或坐标。顶层request_id终态跨正常epoch跟踪；未知/冲突立即停止消费并交finally正常关闭，不恢复补确认。

确认分开保留RX source85和normal_entry_inventory，验证原意图、实际单B0/新66/完整68、源精确减1或清槽；不要求源85必达，也不要求地图变化或057。raw采用已有RX-only脱敏capture，显式role/direction若存在必须zone/receive，不把收包当发包；84唯一写由route和跨正常B0保留的packet_counts证明，仅允许84+1、69+1和可选跨zone64+1。真正reconnect清零不能通过此断言。

非目标资产检查保留完整inventory/GP/player字段/技能/任务/44/合成技巧/全部口袋宠投影及完整原记录；仅允许地图、位置、entity身份、会话投影generation等元数据及有界主人自然HPMP变化。保护资产全差异触发失败，原完整快照仍保存。确认后仅一次resync、正常退出、重新选择同角色核对源后态和完整非目标资产，恢复/重登只64/69无84重发，最后正常下线。raw从run前offset保留至finally，失败保留原报告；不重复已发送未核实的logout。

与root保存工具对齐报告label：`fresh_entry` / `before_use` / `use_result` / `recovered` / `relogged` / `final_assets`；顶层`use_receipt`、`initial_assets`（完整保护资产投影）、最终`status='observed_confirmed_requires_root_asset_review'`。SQL由root另行固定选择，不在驱动拼接。root opt-in参数全部显式：`--execute --gateway-pid PID --output var/t898-return-scroll-actualNN`；目录必须全新。

纯离线检查命令：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/jun/.codex/worktrees/t898/lrmm-web/gateway:/Users/jun/.codex/worktrees/t898/lrmm-web/tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest test_return_scroll_live_driver -v
```

**9项通过**，使用合成快照/原布局合成66、68、85及Mock页面；未联网、未浏览器/游戏/API/SQL运行、未读任何凭据。覆盖fresh数量1/7/99/999、完整八字段、专用角色/静止/六口袋门禁、同图/任意目标地图、缺85仍只按正常入图证明、错方向/角色/epoch、new66之后85不作旧源、mode2不冒清槽、旧session/单证不确认、非目标资产/原宠记录差异、自然HPMP边界、额外84/其它命令拒绝、顶层rid跨epoch、未知结果只留收据且不resync/再次使用。无缓存资源依赖。

未验证：实际正常Chrome/真实8593消费与目的地、B1旧85可见性、实际恢复/重登/持久SQL、拒绝/未决切点/Windows，均由root后续核验。本交付不能称实服通过。独有var产物：**无**，必要可复现材料均为这两份跟踪文件及本记录。提交后停止待root审查；清理由root里程碑统一办理。
