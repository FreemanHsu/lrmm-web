# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`，HEAD以Git为准；main143063a保留，无remote。统一范围见FEATURES，公共接口见CONTRACTS。前阶段记录已原样转存tasks/T616-current-history.md；历史失败报告不重写。

## 授权与运行
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户已授权全部测试服虚拟资产使用，无须逐笔审批；没有现实付费、删除/重置存档、改DB/服务器规则/GM、影响无关玩家、公开服务授权。
最新实际关闭状态 **offline225/retry1，attempt224，login/manager/zone全部关闭**。自有网关PID75912已停止、wrapper13104退出143；18800无监听，无SQL。T616 lease已释放。新网关的fresh225/retry0/lastcloseNone必须另读，不能把旧关闭快照冒作fresh。

## 当前角色与资产
专用slot2 **1707120702** / type0 / serial7716523971272904706。真实223与恢复224均地图023/[180,145]，HP44/44、MP15、Lv10、GP282476、free24/SP5、skill1lv1 allocated4；任务1=2/任务2=1，无357、无装备。槽0/1角色未操作。本批无新SQL。
12占用背包槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3..6=5904..5907各1；7/8=5908各1；9/10=5909各1；11=5910×1。原槽12普通3704已用一次并清空，禁止重跑旧T616准备。
出战active0/resource208/Lv16/variant0/HP122，恢复224为新67 generation1/provenancepacket；口袋1..5五宠资源208/208/341/327/278、Lv16/16/38/38/35，variant1保持。总六宠，无新增或丢失。active基础口袋budget3与恢复active67当前budget0来源不同（T270/T129）；原raw/hash保留，不能伪造为3。恢复位置静止、motion_revision0，下一次移动预算须由真实76确认。

## 本批验收与边界
- T616冻结94e9248真实Chrome：一瓶3704，HP12→44；一张8115，10→9，A4复活；一次8F/BC召唤。三项均正常UI预览取消零POST后唯一发送，权威确认、其余资产不变。
- 唯一resync223→224之后，原driver错误地要求口袋继承budget与active67重入预算相等，原report仍 **failed**。root原包65行、三经济结果、完整资产、新66/67/68/43、八图SHA、218源码与关闭独立复核通过；独立T622复核同意限定准备验收。原记录仅61(3→0)、96/97(已知封包时间)差异；不增加通用raw豁免。
- 根审工具 `tools/review_pet_combat_preparation.py`、proof `evidence/t616-root-verification-01.json`；原报告 `evidence/t616-pet-preparation-actual01/report.json`。原标志source_verified_after/normal_close_verified为false（assert提前中断），root单独核源码与实际cleanup关闭，不改原标志。准备可继续，尚未验证budget0后的移动、宠物战斗、自然357、SQL持久化。
- T617原09d178a→25e76a3已接正常主人/出战宠选择，40UI场景通过，实际宠物单独参战待验。
- T619596dc22/e94cf81接真实B6/B8宠物经验/升级、精确u64字符串和成长后召回；T620四原源/8窗口/109字节变异独立复核完成。旧证据schema通过原raw补只读字段，不改历史文件/哈希。无实际B6/B8新样本。
- T615原24576f0→19a4da1，rootabec934修NPC实体代次与地图代次混同、接受T618同契约；24专项过。真实357未取得，不能执行返程提交。

## 回归
冻结596dc22默认5046项失败25/338；冻结94e9248默认5065项失败60（仅三个历史辅助比较模块），原日志保留。最终两个helper兼容修复后相关76项通过7.602s，所有默认后续Node/UI、图标源像素、8图轨迹阶段补跑exit0且零资源skip。这是分段验证，**不称原完整命令exit0**。另168项schema专项、7成长、28owner/pet、18准备专项均已通过。证据evidence/t619-segmented-regression.json。

## 活跃任务与下一步
T618独立树 `/Users/jun/.codex/worktrees/t618/lrmm-web`，分支codex/t618-pet-leaf-collection，已交5d063f5/e0a0ecb/7ffbcdc，尚未集成。正在只改三独占文件：读取根审failed准备桥接、独立fresh225门禁、仅可信静止seed的budget0首次规划；不改原raw、不猜速度、首75/76权威反馈。其后root集成/相关回归/真实宠物普通战斗、自然357拾取、召回恢复；有真实357后T615返回017神树32提交与SQL核对。
T622独立只读本次实际准备证据，仅任务单归属，无实服权。T616/T617/T620/T621均停工。T621门禁阻断已由T6187ffbcdc修复，root集成待。

## 协作与清理
每个里程碑验收后root核任务停止、补丁等价/实际集成、clean、无独有未归档成果，归档证据/full-history bundle后清已验任务树和临时分支，不等总目标完成。保留main/root/用户分支、活跃或未验成果，不推送/重写历史。
T606/T599/T605/T609/T610/T612已清，见原cleanup证据。本准备里程碑T616两补丁binary等价、无独有文件、完整历史bundle验证后已清树/临时分支/附件，见evidence/t616-worktree-cleanup.json。当前保留T600/T604/T613/T614/T615（任务357/全视觉或功能闭环未验）、T617（仅宠物实测待）、T618（活跃）。T604必要64文件、T614必要60文件已归档；清理前仍须实际重核，无未知进程终止。当前主状态由root维护，短期agent只改任务归属文件。
