# T018 通用NPC单会话状态模块
基线a64cbdf；研究主仓库docs/research/npc-dialog.md与npc.py。只实现纯状态，无I/O/配置/缓存/实服。现服两运行目录125Lua清单与研究副本一致，295纯文本、281打开菜单是候选；策略白名单由主agent，不写死NPC。
独占gateway/dialogs.py、tests/unit/test_dialogs.py、docs/tasks/T018-dialog-delivery.md；独立worktree /Users/jun/.codex/worktrees/t018-dialog-state/lrmm-web。禁止改entry/standalone/UI/总状态。
接口class DialogSession:
- 初始化pending=None,dialog=None,requests={},revision=0,uncertain=False。
- request(request_id,npc,resource,choice=1,revision=None)->(public_result,should_send)。验证request_id ASCII alnum/-_长度1..80；npc_request验证npc/choice；resource严格int正u16；revision若非None必须严格非负int。request同ID同(npc,resource,choice,revision)返回复制既有结果和False，字段不同拒绝。不同ID有pending或uncertain拒绝；最多256ID不驱逐。
- revision=None仅choice1初次联系；有revision时必须当前dialog的npc/resource/revision一致，choice为options中唯一非零ID（不能按位置），无匹配或重复拒绝。策略是否允许打开/选择由主agent预先判定。
- 新请求先令dialog=None，记录独立pending及requests结果，status='pending'，public包含request_id,npc,resource,choice,requested_revision；返回deepcopy，不可调用方修改内部状态。
- receive(parsed,current_resource)->dict|None。parsed为npc.npc_dialog输出；只有pending且npc匹配、资源仍是同值才接受；不匹配/无pending返回None不激活dialog。匹配后状态'received'，revision+=1，dialog={**parsed,resource,revision,request_id}，除非pending已本地closed则status='closed'且dialog=None。clear pending；requests存终态；返回复制的终态。不要把'received'称业务成功，count0可保留dialog但无选项。
- close()->None：清dialog，revision+=1；若pending则标记closed=True但不清pending或释放锁，不造任何包。迟到匹配回复只完成closed，不重新打开。
- expire(request_id)->dict|None：仅匹配pending才置status='unconfirmed',pending=None,dialog=None,uncertain=True；requests终态保留；无匹配不影响当前请求。主agent据此重连自身取得新epoch并重建对象；不自动重发。
- view()->dict复制{dialog,pending,uncertain}用于UI；不要包含requests全集。
测试协议ID/严格类型/防重不重发、重复ID换内容、唯一返回选项与旧revision、close后回复不复活、错NPC/resource/无pending忽略、过期timeout不影响新请求、未知状态阻止新意图、返回对象隔离。仅离线。提交指定3文件，报告有限边界并交付。
