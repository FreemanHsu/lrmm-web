# T1362 单技能3实际独立审查

有限结论：本地已留原件支持一次正常 NPC267 学习技能3、硬刷新无重发、一次完整恢复与正常退出，未发现新增阻塞。未调用根审计函数、wrapper、main、attest、网络或数据库；未修改执行原件。

## 独立重建

- `audit.py` 直接读取原 report/raw，调用冻结同 SHA 的纯解析器与 SkillLearningIntent，而非复述 root-audit。原报告 `passed`，错误列表为空；11 个 POST 全200，严格路径为 login/select/open/四次菜单选择/learn/close/resync/logout，零移动。四次选择为53、72、84、121，open 对应首层1；唯一学习 body 是267实体5:30、revision5、skill3及完整预期 GP/SP/技能列表。
- 原70行白名单采集含3组46双记录（原行11–12、36–37、51–52，1-based；首行有空redactions字段、后行其他字段完整相同）。逐组核实后为67个逻辑包，未删除原件。实际学习区间原行36、38、39、40依次 **46→BE→49→A7**。GP7986824→7982824，SP8→8，49精确正文 `490300000000000000`，新增技能3/level0/allocated_sp0。A7正文/选项/编码状态与公开dialog完整匹配。
- 真实模型重放与完整公共 receipt 一致；重放使用局部序号1..4，绝不冒充网络全局RX序号。root最后派发前像时间2322560194.854，driver前像2322560012.68425，两者不是同一快照；分别重建四证均通过，body/after/receipt/raw全部相同。
- 从 fresh_entry 起的11个完整在线快照均通过全入图原包/资产重建。848、849各有唯一66、68、43、44、4A及六67；恢复4A包含新增技能，恢复没有49或BE，也没有新增A6业务发送。历史receipt只增加prior_session=true，没有把新入图包补作旧ACK。
- 对完整稳定资产另作独立副本比较，只允许4000GP和新增一个技能记录。完整背包八字段、装备、任务、旧技能、SP、XP/GP、宠属性及合成技术由完整原入图/快照核实。六宠每只120B跨恢复逐字相同（无需96..99例外），同entry完整宠行相同。主人14stats前后均为 `[0,17,5,15,5,3,3,1,5,0,73,15,73,15]`，budget4及位置105,106保持；MP15未被稳定资产函数的忽略项掩盖，原66/恢复跨entry完整stats门另核。没有自然BD事件、没有timer例外。
- 硬刷新前后 packet_counts 完全一致，取消及刷新零POST由记录的浏览器请求日志与流程标志支持；本次未单独再运行浏览器。最终完整恢复快照之后，白名单raw尾部0包，无晚经济观察。

## 认证、关闭、归档

原认证记录为slot2/1707120702，初始848/manager1；恢复先完整关闭848的login/manager/zone，再849/retry1/manager1，未使用额外认证重试。最终terminal与独立offline-after原件均offline850、ready/connected=false、world=null、latest=[]、pending=null，last_close849三角色完整，zone_connections0/handoffs空。完整transport显式保留manager_login_result=null。原active lease与released lease除状态及新增释放字段逐项相同，执行17.084秒处于授权UTC窗口内，释放在结束之后，报告/raw/root-audit及runtime/active SHA绑定通过。

581份tar均为规范相对路径regular成员，无重复/越界路径，成员大小/SHA与manifest及report一一同；564个已跟踪路径逐字节 SHA 匹配执行提交962cce54cb3c4398ec651a4f8b2707bd2ca5c004，17个仅归档路径明确列在audit.json，不冒称Git跟踪。217份已加载backend源逐项匹配加载提交bc78a243c475c08cb383d3dd952ba8fb0359a99f，runtime绑定deployment原件。审查时581当前文件仍同执行SHA，但历史真实性以归档为依据。

原report SHA `61c5a04b3dfb393eb79e18e32d2eca5d61571e8e996b32d71e43321c69427baa`；raw SHA `34c356a23fb382d145258442866bcda0b9c6f28b64d698512f7cfe2c56d81762`；tar SHA `03cfad9a0deddb899306deeaae02b0be72958e0b0c1e74370332167a8e893e2c`。

## 原失败与有限边界

根审计01原失败源码/日志保持：完整transport比较漏manager_login_result=null，并非实际关闭失败，02正确通过；本次直接按真实完整字典核验。自身audit-01也保留：错误要求两个不同时点前像相同；audit-first.py为当时原脚本。audit-02/03通过，不覆盖原失败。

原包是白名单采集，并非完整网络抓包；认证/关闭仅独立核对既有过滤元数据与完整状态，没有自行观测socket。原parser/model/helper复用可能共享实现盲点；额外原字节顺序、整数算术、完整资产对比和tar/Git核对减少但不消除该限制。未执行SQL，不能声明数据库已保存；本次没有活动宠，不能推断全局活动宠HP/MP跨入图债务已修复。技能只学习0级，不包含分配SP或施放。所有实际动作不得重放。
