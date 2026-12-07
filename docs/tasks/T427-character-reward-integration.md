# T427 角色奖励会话与初始地图资源集成

基线d5573b6，root顺序审查并集成T424 `cadbd6d→dee0692`、T425 `4f83272→af604c6`/`52dd693→832b087`、T426 `9440484→ed00be5`。本任务不重复旧角色奖励或成长加点。新角色仍以T419实际资产为前态，真实唯一领取和地图出口由T429工具后续执行；本文不声明本批奖励已实服通过。

## 实现

Standalone以固定 `var/starter-reward-characters` 使用T426注册表，保留旧单journal接口供旧schema组件兼容。实际66成功后按当前选角身份绑定已有本；读取summary/candidate不登记，完整空资产/当前菜单/靠近位置基线核实且玩家确认后才创建新本。基线允许已自然取得的GP/SP，目标保存两项余额。当前部署登录使用本地配置单账号，命名空间仍是该部署slot/name/type，不能当成多账号认证。

每个操作捕获journal对象、身份、epoch/client/world/zone/entry；send guard、观察、迟到drain/定时器、恢复abort和post-entry都核归属。切角保存原operation和局部fault，回到原角色仍能通过完整重登比较未知结果；旧回调只结束自己的原记录，不向新角色发事件或中止其连接。正式退出后允许精确原envelope只读查询上一个角色收据，当前另一角色不能用此路径查询/发送。新epoch前端revision重置已由d5573b6完成。

旧slot1/name1707120701/type0只读旧本；其墓碑、规范digest、文件字节不改写。全局epoch从旧本/注册表恢复，新注册本继承水位。注册、epoch写入中断或磁盘/CAS异常保持不明，禁止重发，仍可正常退出；具体耐久边界见T426。未覆盖所有新手重复领取/非空资产原版分支，完整功能范围保留。

## 验证

- root T424 diff审查及18项新角色baseline/journal定向通过。
- T428独立只读审查session补丁 SHA `cf4f777fb069c53ae51127d6884a79116d2efe1606cec48995a6d9ba0220372d`，48项旧会话/原Connection与cross-zone测试通过；未发现其范围的具体跨角色发送/迟到回调缺陷。该审查不覆盖之后生产开关与fixture调整。
- 新角色会话使用合成原packet reducer和临时真实journal：候选读取零登记，GP12000/SP5，单次发送；A→B相同request ID独立；旧排队sender零写、迟到drain不发布/abort新角色；A观察故障→B→A完整匹配重登只清A观察故障并保留墓碑；旧身份永久预留；存储失败不阻止退出。
- 首轮85项出现8项失败：7项旧生产集成fixture仍用已保留只读的旧角色领取，1项假设epoch必须写旧文件。保留`var/t427-session-regression.log`。将生产API/真实Connection测试改为新slot2并检查新独立子本；旧schema适配器测试显式保留原旧journal实例。未删除原发送/fsync/源观察/切图/69/退出断言。
- 同时修复已存在的正常退出后精确原intent只读查询：只允许offline/client=None或当前已绑定身份，异角仍拒。定向第二轮 **96项通过，2.546秒**，日志`var/t427-session-regression-02.log`。包含T426的27项registry、6项新session和实际Standalone/原Connection路径。

T425主库独占重建15资源，4项原文件像素测试9.796秒通过，无跳过；root核独立构建与agent完整输出相等、63份归档逐hash一致，目视动作1八方向接触图。主cache/manifest更新；资源真实性和实际页面验收分开。证据`docs/evidence/t425-root-integration.json`，原agent63文件已归档 `var/milestone-archives/t427/t425-beginner-monster-art`，不能清除后再声称可复现原产物。

当前运行网关尚为43e1551/offline66，未加载本批Python；未重启/登录/发送新奖励。默认回归、重载及T429实际操作后另补当前证据。活跃T429只准备root工具，无实服权限；T424/T425/T426/T428停写。里程碑后统一检查集成补丁等价、独有成果与档案再清理任务树，保留T429活跃树、main和主集成分支。

扩大默认检查发现早期合成fixture只填pets或替换GameClient时丢失slot/name/type、直接从offline注入66而未建立entry_generation。新角色门禁因此拒绝操作；root只中止本次卡在预期写入事件的离线测试PID6443，未动网关。补齐选角身份/entering及重连继承，仍走生产归属检查，未修改结果期望掩盖错误。原完整失败日志与相关193项结果保留；新增修正后的选角/旧timer/背包历史/地图/治愈相关56项2.218秒通过，默认后续结果另记。

最终默认回归 **3461项Python/113.318秒、全部默认Node/地图/轨迹通过，无资源缺失跳过**，`docs/evidence/t427-regression.json`绑定最终工作树指纹与日志。完整03轮最后8错误为两处pet fixture覆盖选角身份，补齐后04轮全过；公共旧收据内存mock显式声明legacy模式。没有放松生产归属/存储失败规则，也没有只改测试结果。T429全文已root审查、14项定向通过并集成eef657d；实际奖励仍未发送。

里程碑清理已执行：t419/t421/t422/t424/t425/t426六工作树及临时分支删除，全部7对原/cherry补丁逐字一致；T425全部64文件（含archive-manifest）先归档且逐字核，六分支bundle已verify。保留main/current/t429，未推送。附件解除，证据`docs/evidence/t427-worktree-cleanup.json`。
