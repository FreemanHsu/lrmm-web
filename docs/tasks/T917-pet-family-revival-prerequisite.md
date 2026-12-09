# T917 · 修正宠目标族复活前置并复用正常单次驱动

T915 actual01（49179311）只登录509→正常退出510，8D/98均零；在正常召唤select_option超时，原failed报告保留。root核清原因：341/327/278当前口袋variant1为待复活，PetUI.sourceSupported与既有原召唤明确要求variant0；T908将历史variant1作为施法资格的结论错误。原T348/T354/T664复活证据和当前产品复用，不放开召唤限制。

root负责公共契约/产品profile与UI由1改0、关联离线合成前提和记录；当前341口袋3、8115物品槽2×8为fresh509观察。所有真实游戏由root唯一执行，下一次先用1卷轴复活，再完整新入图/权威记录核variant0，之后才沿T915单次21。不绕过原规则、无修改DB或重复消费；未来15同样先复活，18另排。

短期agent任务：只修改 tests/browser/test_pet_target_live.py、tests/unit/test_pet_family_live_driver.py及本任务的交付段（不可修改root段）。基线由root派发。CLI仍只固定三profile/单次施法；固定可选 --revive-first 仅15/21，在已授权root执行时从当前8115槽2与待复活源精确匹配预览/取消/一次C3→A4/85；复用OwnedSession正常UI、完整资产/原包，恢复/异常不重发。复活后当前variant0且完整可信投影、可能A4转换origin不能误用旧record_hex字节30核投影：如需完整新67，应在召唤前至多正常resync并要求仅64/69，按复活后新baseline继续。无该flag默认要求已存活0；旧历史20 helper兼容保持。先确认此产品支持的复活实际语义（T354/T664已有证），不要制造fake事件。追加有意义的前置状态/一次消费/不重试离线测试，提交待root审，不执行任何Chrome/API/SQL/SSH/网络/游戏，不改其他文件或公共源码。不要额外复制登录/恢复框架。

任务完成标准：有限driver补丁、测试、原失败定位说明、未验边界，树干净后停止；独有var列出。主库源码与缓存不由agent改。
