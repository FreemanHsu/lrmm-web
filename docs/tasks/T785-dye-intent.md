# T785 · 染色纯协议与双证意图

任务基线由root给出。必读T783研究和证据、gateway/dye_profiles.py、CONTRACTS最新T784–T787、consumables.StatItemUse及相关测试。已确认三项固定角色发色、84源03、FC通道0与源85双证，同色也消耗。当前三项17字段已root只读核同。目标仅纯编解码/意图，不做会话、UI或游戏。

修改范围gateway/dye_item.py、tests/unit/test_dye_item.py及本task。提供dye_use_request(source)、character_color(body)、DyeItemUse(request_id,source,item,*,color_before)与约定方法/字段。严格类型/普通记录/两证任意顺序与重复、源冲突/颜色冲突、full68不得当旧ACK、finish未决与终态不可变；public独立clone，不修改输入pocket或player。不需要重复HP/全框架测试。

独立worktree，不读私密配置/联网/API/SQL/Chrome/游戏/进程或root缓存。提交明确代码、测试与未验边界，写task，完成即停止；root审查后顺序集成。
