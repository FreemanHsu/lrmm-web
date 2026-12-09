# T1039 root单次封装复审

结论：最终读取版本 `var/t1039_root_runner.py` SHA256 `6571e2a06ca4f799b65db425dc58b08ccd63ccad12daa57b4c6456b6def8056c` 在本次有限范围内可交root继续集成审验。已反馈的两处关闭缺口由root修改，本次最终纯探针22项全部通过。仅只读主库与归档、写/tmp探针和本文，没有修改产品/测试/封装，没有网络、网关、实服、数据库或进程操作。

## 发现及修正

1. 原 `close` 和logout `prewrite` 调用默认 `exact`，要求ready=True；会阻止已证明同epoch/retry/last_close、当前同角色且zone1的自有online但未ready连接正常退出。root新增 `online_close`，仅关闭使用 `exact(...online=False)` 加phase online/connected/player name/type/zone1门；业务cast仍必须ready。最终探针验证未ready自有online允许关闭，cast仍拒绝；新epoch/retry、换角色、zone0、handoffs和last_close漂移均拒绝。没有放宽未知世界归属。
2. 原最终关闭证明少handoffs空，合成offline残留handoffs会被标exact_close_verified。root补mode standalone、handoffs空、latest空；最终探针确认残留handoffs拒绝，完整正常关闭接受。原问题保留在此记录，不沿用旧版本审查结论。

## 写入及请求ID

`write`先prewrite，实际POST的route guard再prewrite；两次检查都在父类guard将本次请求append之前，因此不会把本次动作误判重复。pure probe实际复用 `OwnedSession.write/guard`，一个fresh9预期body经两层检查只记录/放行一次；之后相同路径拒绝。

root prewrite只核路径/场景，完整body仍由父类armed expected精确比较。fresh=True时父类要求canonical UUID字符串、与本次历史request_id不重复，再将其并入expected进行完整相等检查。Python预期body无request_id而实际UI POST带新request_id可通过；坏UUID会route abort且不记录发送。没有在第二次prewrite丢掉或改写目标revision。父类继续负责origin/POST武装/source fingerprint，root没有替代该门。

业务路径仅login/select/固定9/logout，异常世界未建立时仅带epoch+selection_id的cancel。每个路径至多一次；发生HTTP未知时已记录请求，不得再次发送。cast的剩余完整身份/expected/目标/正常UI冻结检查由现有driver与产品守卫承担，封装不另造意图语义。

## 认证边界

归档helper实际SHA核同 `2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1`。只从本次journal offset读取<=2MiB完整尾行，再按initial/current event id和snapshot bridge_ms截止；白名单过滤字段，不复制token/口令。实际03归档epoch714→715原事件重放通过；额外探针验证旧epoch、有zone、有world、已提交select后的auth cleanup拒绝，插入token/password字段不出现在过滤结果。

普通select只接受唯一HTTP200 login，初始成功或一次明确原manager0/LoginRejected→完整login+manager关闭→next epoch/retry+1 manager1；原协议计数、phase链、selection_id及last_close都由原helper约束。清理额外timeout只按原known完整关闭证明与纯认证链接受，不能给业务继续select授权。两次auth调用无请求append副作用，仅保存已证明context；这不是重复login或select。

select已经提交后如果又变成未知selecting，原helper的requests长度门会拒绝接管；不会用当前角色列表替换本次world。此时保留停止证据交root处理，不自动扩认证链。

## 精确关闭与剩余停止边界

正常online关闭先验当前归属，再在路由守卫fresh重验，最后核epoch恰+1/retry不变、完整对应login/manager/zone close、offline无world/pending/ready/latest/handoffs/zone。selecting cancel走原服务端selection_guard；已attempted cancel或已记录logout/cancel禁止重试。修改后不会因ready不足单独泄漏已识别自有online连接。

范围仍有限：未到可证明selecting、未到带已识别player的online（例如纯login/characters/部分加载），或操作自身恢复已切换epoch，不会盲目logout新context。这些是明确停止条件，不是已处理全部异常；本轮若遇到须保存实际边界交root。源/lease hash变化也阻止动作，不能把自动关闭已获授权作为忽略归属变化的理由。

普通logout API本身无epoch参数；客户端两次检查到服务端实际logout之间不是原子事务。此封装依赖root已确认的独占lease和无并发操作者，不能声称在任意外部并发下服务端不会误关替换world。无需为本次扩产品；实际执行前继续保留独占约束。

## pin与期限

入口核runtime/lease哈希、root/active/purpose/character/slot/max_cast、script/runtime绑定、runtime attestation<=120秒及lease未过期；full driver_source_sha256与backend source_sha256分开核，没有把200 backend字典冒充完整driver sources。manifest/cache bytes+SHA、HTTP pins、fresh offline predecessor及PID监听/cwd由main原有只读检查负责。本次未执行这些网络/进程检查。

prewrite和route guard每次再次核script/lease SHA；login/select/cast都核UTC期限与已有errors，logout/cancel可以在过期后按精确归属收尾。纯探针验证过期cast拒绝、精确logout允许。父类对非logout继续核完整source；因此cancel遇source drift仍可能保守停止，不声称任何源变化都能自动关闭。冻结runtime是已验证内存值，后续不依赖重新读取未固定内容。

## 离线探针

`/private/tmp/t1039-envelope-probe.py` 直接导入最终封装及既有OwnedSession，无浏览器实例/网络；mock仅替代page/route/state、hash读值及响应上下文。22个布尔断言全部通过，涵盖双prewrite单记录、重复路径、UUID、归属变化、ready关闭区别、期限、终态、实际03认证边界和journal秘密字段过滤。此验证不等价于新mode集成测试或实服成功；最终driver mode交付和完整加载pin仍由root执行前独立核验。
