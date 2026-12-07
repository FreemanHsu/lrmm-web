# T392 root真实普通穿脱主验

工具e593c10，loaded2f19f85，2026-12-07 10:17:38–43 UTC，原报告observed，SHA e5e8f86bbc5d828943c07af0f406092aa4ef4771478da6db069cc4e8238fc14c. root核115源码SHA、62实际HTTP静态响应、6截图；正常穿回图已目视，无浏览器错误，正常offline52/close51 complete，3连接关闭。

唯一POST为login/select/unequip/equip/logout，正常bag预览取消零请求；9004×1 option8/10 synergy194/24 duration0由装备6→服务器首空背包19，再独立确认后背包19→装备6。所有其它inventory字段/槽位及金币4172224835严格不变，最终完整inventory恢复；8宠身份、原始record/source/generation保持，合法出战stats变化由服务器驱动。

root额外从已有自有网关非认证capture提取epoch51包，原工具raw_wire_capture=false保持不改。root-equipment-packets.json保留入图BC及真正交易起点index40；后12包严格85→BC03→宠BC0/1/2→8B，再85→BC03→8A→宠BC0/1/2。实际85完整记录、actor22/slot6/reason0、角色BC与快照逐字段相同。此样本有3宠BC，不推全机制必须固定三包或全部特效完成。

角色HP/maxHP：39543/39543→37609/37609→37609/39543，装备恢复不等于自动补满生命，禁止用本地假值覆盖。正常reload+同步同两收据、零动作；最后仍map111/(176,116)。后续SQL、重登及未决网络故障尚待，不把此正常+刷新子范围当完整装备功能完成。
