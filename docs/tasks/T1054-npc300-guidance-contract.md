# T1054/T1055 · NPC300咨询与任务165有限实施合同

共同基线e14ff3f8加本合同提交（以实际新任务工作树HEAD记录）。T1053及T817原证为必读；当前113可见性/菜单/部署未实服核，不把历史放置作当前权限。root owns公共会话、dispatcher、HTTP/SSE、共享门、正常NpcUI/任务组件与验收。下一新增玩家流程为原1→2→12→32；22与116保持范围外，原有通行物则停在合法批准回复，不制造12按钮。

## T1054纯模型

只新增gateway/npc300_guidance.py、tests/unit/test_npc300_guidance.py及本任务独立记录。没有I/O/导入执行/网络/配置/缓存更改。输入API：GuidanceIntent(request_id, action, expected, *, npc, sequence)，action严格check_passage(choice2)或ask_guidance(choice32)，expected严格完整{quests,gold,inventory}，沿现quest_action._expected语义但不依赖私有函数；npc0..63、sequence安全整数、requestID现受控80字符。完整任务日志>=200首批保守拒绝ask_guidance并明确是网页限制；其它raw u8状态保留，不擅自命名。

方法：public()深拷贝；mark_write_started(sequence=...)同步只授予一次，实际send前root调用；observe(body,sequence=...)只按真实写入RX floor后42/A7，43只能unconfirmed；finish(status=unconfirmed)稳定终态。request(npc,action)只编码对应A6，不提供任意choice。精确原文本/选项字节使用T817；其它NPC或无关包不得当证据，畸形新相关消息原子拒绝并交由root封不确定。

public字段kind=npc300_guidance、request_id/action/npc/resource300、choice、expected、status、may_have_sent、initial_sequence/write_sequence、observed({quests:映射,dialog:原安全解析结果}或None)、branch(no_pass/pass/guidance或None)、result、persistence_verified=false。status只pending/confirmed/reply_observed/conflict/unconfirmed；result具体说明public quest结果，不造奖励/隐藏写/保存。可额外导出纯函数expected_quests(action,expected,branch)返回合法整表投影供root审完整世界；不得投影到world。

check_passage：实际无物A7精确12选项且无165/167写→reply_observed/no_pass；有物A7精确22选项时，before165/167等1者各需本次42→2，集合非空且全双证才confirmed，否则空集合仅reply_observed/pass。若已有42后收到无物回复或不匹配42/其它任务变化为conflict。ask_guidance：before165缺失或!=1需本次42/165/1+精确单正文A7才confirmed（缺失started，其它restarted）；before165=1只能reply_observed/already_active，收到意外42为conflict。A7/42所有合法先后顺序；重复相同42允许或拒绝须依据原现模型并明确，不得重复计算任务次数。终态不可被迟包补成功；root负责终态持续保护表/迟到矛盾监控并恢复，模型不得吞后让root误以无需监视。

测试覆盖11通行物不本地猜分支、165/167独立缺失/1/2组合/原始状态、ask重启/进行中/200边界、双42与A7排序、单证/43不补证、错误NPC/旧序列/畸形/重复/未知文/脱离原options、actual-write一次、深拷贝及终态；全部离线，不添加mock成功到产品。

## T1055 NPC300普通原资源

只改tools/build_npc_assets.py的受控NPC300登记、对应原源/回归窄测试、任务与独占var产物。N0300→卡勒尼/np073/type51，SHA以T1053记录现场核同；复用普通原NPC链，核原帧/锚点/像素、旧38输出逐字不变。独占var/t1055-assets，不写主库共享缓存或manifest；root顺序接共享缓存和正常页。禁止扩NPC服务/其它演员/地图。必须保留清单全部独有文件与可重现命令，未验收归档前不清树。

子任务只交付待验收；禁止实服/HTTP/SSH/凭据/进程/登录/移动/退出/故障注入。所有新context显式gpt-6-astra/high，独立codex分支，root保留唯一实际操作权。
