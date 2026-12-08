# T785 · 染色纯协议与双证意图

任务基线由root给出。必读T783研究和证据、gateway/dye_profiles.py、CONTRACTS最新T784–T787、consumables.StatItemUse及相关测试。已确认三项固定角色发色、84源03、FC通道0与源85双证，同色也消耗。当前三项17字段已root只读核同。目标仅纯编解码/意图，不做会话、UI或游戏。

修改范围gateway/dye_item.py、tests/unit/test_dye_item.py及本task。提供dye_use_request(source)、character_color(body)、DyeItemUse(request_id,source,item,*,color_before)与约定方法/字段。严格类型/普通记录/两证任意顺序与重复、源冲突/颜色冲突、full68不得当旧ACK、finish未决与终态不可变；public独立clone，不修改输入pocket或player。不需要重复HP/全框架测试。

独立worktree，不读私密配置/联网/API/SQL/Chrome/游戏/进程或root缓存。提交明确代码、测试与未验边界，写task，完成即停止；root审查后顺序集成。


## 交付 · 2026-12-09

基线 `d8009d84ef11cbf99562138f023550ae4c72ab13`，独立分支 `codex/t785-dye-intent`。实现仅新增 `gateway/dye_item.py`、`tests/unit/test_dye_item.py` 并更新本记录；没有改共享profile、会话、配置、UI或缓存。

- `dye_use_request(source)`严格整数0..79，固定原三字节84/source/03。`character_color(body)`只收bytes/bytearray、完整4B FC/通道0，u16LE原值，无投影写入。
- `DyeItemUse`只用已核三项固定profile、完整普通八字段count1，构造时捕获当前u16颜色。request_id沿既有纯宠药意图的1..80 ASCII字母数字/下划线/连字符格式；公开request_id/source只读属性，public每次深拷贝且字段严格符合CONTRACTS。
- 源85实际清槽和匹配FC支持任意顺序/重复；同色FC有效但不免消费。非源85/无slot和仅袋状态缺席不能补消费证明；源替换或消费后再出现、颜色不符终止conflict，保留实际观测色值和先前真实消费证据。
- full68只将pending终止unconfirmed，不增加任何证据；confirmed/conflict/unconfirmed全部锁存，迟到输入（含畸形输入）不改变终态。finish只允许unconfirmed/conflict，不覆盖既有终态。pending非法方法参数/非dict或非规范字符串槽键原子ValueError；实际源槽异常记录为conflict。所有观察不修改输入pocket；模块无player参数或状态写入。

验证：`python3 -B -m unittest discover -s tests/unit -p test_dye_item.py -v`，18测试全部通过，0.005s。涵盖80个编码槽、全部未知FC通道拒绝、三profile/两顺序/原同色、严格类型及普通记录、部分证据重复、源与色冲突、full68、终态与public隔离。未重复HP/全框架测试，未扩研究。

未验边界：实际FC/85双证、服务器拒绝/单证断线、写前RX floor和共享经济锁/去重、正常页面渲染及正常重登/存档均由root后续接线验收；本次离线通过不是实服或耐久存档证据。无网络/API/SQL/Chrome/游戏/进程/私密配置/共享缓存操作，无独有var产物。提交后停止，待root顺序审查集成。
