# T1425 · 根普通返城外壳有限审查

修后限定范围未见新增确定阻塞。主wrapper冻结SHA `0adb647a1f78f9524b633d59337f7617184098f3a802bdf3552e395f327fda9b`；T1419 adapter `9dbfab747f728b6bc30a11755f96590ab00b605855f6993f642adc27d0a1c9ef`；assets `fc957dc465c25149de473436c36f66380a3c5c49a582906f01df2af380720a79`。只读源码/具名已脱敏历史证据，只写本目录；未import wrapper/main/prepare/execute/attest或接触网络/UI/SQL/进程/服务。

## 确定缺口与修复

初读wrapper finally在记录close/结束字段后直接归档raw与审source，最后才写report；归档边界/read/write或source异常可跳过最终持久化，磁盘留下旧running或缺cleanup结果。root已最小修：立即save，raw与source各独立try，最终再save，browser.close仍外层finally。

修后抽取真实finally语句AST，全IO替身，分别注入raw边界失败、raw及source同时失败：都两次保存report，第一次已存normalclose/root_action_required/end；第二次保留原业务failed并记raw_archive_error和独立source_hashes_stable/error；browser.close总执行。没有执行main。probe02/checks02记录结果。

首次probe01保存源时root已并发修复；因此旧“归档失败应外抛”断言失败。日志保留，不能将其当修前动态复现。修前缺口依据最初工具读取的完整finally源码；未取得修前SHA，不伪造。root-reviewed01.py实际是修后冻结字节。

## 历史前件、来源与限定写入

仅执行sha/read/prior_reference三个无动作函数的AST，真实T1400报告/raw/rootaudit/T1404独审/release、T1405所选保存及release七pins全部核同，取得原860/111/色22176/GP7982624完整末态。根报告passed/normalclose/source stable/errors空、独审与release原report/raw绑定、保存complete/console_logged_out/evidence stable/offline unchanged/release结果SHA均核。不是新fresh映射成功，不制造未来返城结果。

main在任何prepare/execute动作前调用prior_reference；source map冻结pins文件、全部具名前件、adapter/assets、当前browser/公开gateway/web及原认证依赖。当前操作权由新root runtime/lease与fresh offline建立；不能把历史808的offline861强行当当前全局offline，期间其它自有已结束任务不属slot2资产前像。execute再核runtime/sourcecommit/产品加载、UTC新鲜度与精确180秒、预算真int、当前offline全字段、lease SHA。只有原root auth/select槽2/name1707120702，未另造账号或认证。

adapter路径白名单只有login/select/cancel/logout/唯一use-return-scroll；180秒、零move/buy/resync/学习。arm与dispatch均idle完整资产核、choose普通8593槽1全记录/精确capability，dispatch真canonical UUID及完整body。return_anchor仅实际派发边界使用，未进入continue_回滚；真实request列表必须唯一同body才可认领转图。已进入continue_保守不回退，不重发未知/拒绝；同源空心跳按既有有限规则核而非业务计数或盲忽略。

## 转图及清理

正常返回候选先落snapshot，再return_transition核真实原B0/66/68、六67计数、同retry/epoch+1、原69与可选64/65/B1、端口/handoff/transport原链、当前owner/entry_generation完整，随后adopt+anchor；这一步明确ownership_only，不要求目的地057或完整资产成功。之后才verify_receipt/commandcounts/057及完整ReturnScrollUse、六原宠/8326/owner14stats/GP/44/技能/任务资产核。错误落点不探索、不重卷，保留已认领当前上下文正常关闭。

close设置in_close，state包含T1415 waiting_close防递归、≤40秒等待并返回accepted最新状态的窄修；自动恢复仅cleanup_only，不新增resync。正常B0正在transitioning且唯一真实派发、retry相同，不误报自动恢复。close碰到已完整新online entry会先return_transition，再由原Base.close精确退出；尚不能证明新entry时宁可失败保留root_action_required，不猜归属。T1415竞态代码沿已审形式静态核对，本轮未重造认证/转图替身框架；实际auth/多Zone close仍须真实原件验收。

原Base最后完整normal-close断言保留，归档/审计异常不再抹掉结果。实服未进行、未来返城落点不预言、没有学习7/保存/全局活动宠生命修复结论。完成停止。
