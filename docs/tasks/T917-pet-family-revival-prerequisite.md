# T917 · 修正宠目标族复活前置并复用正常单次驱动

T915 actual01（49179311）只登录509→正常退出510，8D/98均零；在正常召唤select_option超时，原failed报告保留。root核清原因：341/327/278当前口袋variant1为待复活，PetUI.sourceSupported与既有原召唤明确要求variant0；T908将历史variant1作为施法资格的结论错误。原T348/T354/T664复活证据和当前产品复用，不放开召唤限制。

root负责公共契约/产品profile与UI由1改0、关联离线合成前提和记录；当前341口袋3、8115物品槽2×8为fresh509观察。所有真实游戏由root唯一执行，下一次先用1卷轴复活，再完整新入图/权威记录核variant0，之后才沿T915单次21。不绕过原规则、无修改DB或重复消费；未来15同样先复活，18另排。

短期agent任务：只修改 tests/browser/test_pet_target_live.py、tests/unit/test_pet_family_live_driver.py及本任务的交付段（不可修改root段）。基线由root派发。CLI仍只固定三profile/单次施法；固定可选 --revive-first 仅15/21，在已授权root执行时从当前8115槽2与待复活源精确匹配预览/取消/一次C3→A4/85；复用OwnedSession正常UI、完整资产/原包，恢复/异常不重发。复活后当前variant0且完整可信投影、可能A4转换origin不能误用旧record_hex字节30核投影：如需完整新67，应在召唤前至多正常resync并要求仅64/69，按复活后新baseline继续。无该flag默认要求已存活0；旧历史20 helper兼容保持。先确认此产品支持的复活实际语义（T354/T664已有证），不要制造fake事件。追加有意义的前置状态/一次消费/不重试离线测试，提交待root审，不执行任何Chrome/API/SQL/SSH/网络/游戏，不改其他文件或公共源码。不要额外复制登录/恢复框架。

任务完成标准：有限driver补丁、测试、原失败定位说明、未验边界，树干净后停止；独有var列出。主库源码与缓存不由agent改。

## Agent交付（有限驱动；实服未执行）

只修改授权的driver、family unit与本交付段。固定15/21默认variant0；保留20历史helper。新增可选`--revive-first`仅15/21：正常宠物面板选择8115槽2与固定口袋、预览/取消零POST、重新取完整前像后一次确认。一次预算在点击前保留，错误或未知不重试；沿OwnedSession捕获完整快照、RX原包与正常关闭。无新登录/恢复框架，无产品源码改动。

复用T348/T354/T664语义：8115复活只改变同一口袋variant1→0及HP/MP满，不自动出战、不移动口袋、不扣金币；卷轴复活分支不要求宠等级低于主人。A4保留原67/origin（byte30仍1），先由现PetView.revived与owner投影逐字段核真实当前行，再核同代唯一C3、ordered A4→85和精确一张消费。确认后一次正常resync，要求新entry仅64/69、完整新67/variant0和资产保护，通过后才建立后续施放baseline；不改旧record_hex来伪造新证。结果未知/冲突时保留failed与现场，正常关闭，不自动施放。

正常召唤等级规则与复活资格分开。root已核`docs/research/pet-summon-storage.md`原hero等级限制，Lv15主人无法让Lv38宠成为本轮可靠施放前置。driver增加同代真实90/精确rejected收据/零roster变化验证；拒绝后只同步核资产、正常退出，不召回、不施法、不重召。结果记`observed_summon_level_rejected_requires_root_review`与`not_attempted_summon_level_rejected`，不将其记为随机施法失败。原actual01仍是选择待复活宠UI超时，零8D/98，原failed报告不改。

按root最新安排，本路径仅保留有限可选工具，**本任务未执行任何真实复活、召唤或施放**；主线另行使用arlen1707已有存活出战2034/2035的21lv7/15lv7，不再将这次复活或Lv38召唤作为首次实服依赖。本driver仍只有原三profile，不擅自扩展7级路径。

离线验证：family专项19项、旧target专项8项通过；另一次`test_pet*live_driver.py`通配检查共172项通过（其中family当时18项，随后新增完整mock UI/新67恢复正反例后family19项通过）。覆盖默认拒绝待复活、固定8115完整源/布尔/数量/附加字段、count1清槽与count8减1、A4/85缺证/反序/多份/错代、旧origin保持、完整新67恢复、仅64/69、复活点击未知不重试、90匹配/拒绝恢复/不重发，以及原T899真实历史20失败与恢复资产兼容。所有新增后态及包向量明确为离线合成，不冒充实际观测。

未验边界：当前可选8115正常浏览器/实际A4与85、实际90、实际恢复保存均待root按需执行；没有新增真实15/21、随机成功/失败或罕见切点证据。未访问网络、Chrome、API、SQL、SSH、凭据或游戏进程，无独有var产物需迁移。提交后停止，里程碑验收/集成与安全清理由root统一处理。
