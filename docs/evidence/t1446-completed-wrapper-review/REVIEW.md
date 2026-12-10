# T1446 completed7 外壳有限审查

结论：当前冻结源码范围未发现具体阻断。仅离线读取与 AST 提取方法控制检查；没有 import 或执行外壳、attest、prepare、execute，也没有网络、SQL、凭据或游戏操作。

## 调用与零业务边界

`var/t1444_completed.py:55` 的白名单仅 login/select/cancel/logout/resync。认证及关闭直接调用真实 AuthBase 原门，不进入旧 LearningOwned 的学习分支；额外业务路径一律拒绝。恢复需硬刷新零 POST 已确认、完整资产复核、相同 context、无 errors/cleanup_only、未过期与源稳定。dispatch 才冻结 before/metadata offset/精确 origin_close；继承原 guard 的未派发回滚，不开放第二次恢复。

`var/t1444_completed.py:48` 在 fresh/recovered 认证或资产检查前保存真实 candidate_unvalidated。归属先按原 auth proof 认领，资产失败仍保留候选并可走继承的正常关闭。继承 `var/t1422_learning.py` 的 state/close 保留第一次在 close 发现自动恢复时的有限等待和 cleanup-only adopt；不增加业务或显式恢复。finally 先保存 report，再有界归档 raw，并记录源稳定性；原 actual874 failed 报告完全不修改。

## 来源、租约与原失败绑定

`prior_reference` 强制五项 actual report/raw/root-audit/released/独审 pins，并全项 SHA；原 failed 的确切错误、已确认 allocation/cast/end 与 completed_recovery=False 均保留。最终状态断言已对齐 T1443：`independent_local_evidence_verified_with_original_run_failed`，report/raw SHA 同时核同。

prepare/execute 分开，旧 offline875 完整前件重复核；执行源包含 pins 文件本身、helper 和全部 browser 源。执行核 owner/角色/phase/purpose、true-int 180 秒零业务预算、UTC 有限租约、runtime/deployment/source/HEAD 与 active lease SHA。关闭可在普通到期/errors 后走原精确清理；源/租约遭篡改仍保守拒绝，不声称无条件关闭成功。

## 有限亲验

`check.py` 只提取实际 CompletedOwned.snapshot/prewrite；使用明确合成的 AuthBase、状态、时钟与资产回调测试控制顺序，并非真实资产证明。`check01.log` 五组全部通过：候选在认证/资产失败时保留；recovered 先认领再失败；业务/第二恢复拒绝；刷新/错误 body/cleanup-only 门；源变化和到期拒恢复但允许原关闭分派。没有本轮探针失败。T1445 的九项资产检查为他方结果，本审查仅核其 helper 最终 SHA，没有冒称重跑。

## 执行前件与范围

root 仍需生成固定 pins（含最终 T1443 审计及其来源）、冻结 runtime/lease/source closure，并 fresh 核当前独占现场与 offline875。新实际尚未发生；本报告不证明未来重登、恢复、关闭或保存成功。实际完成后仍须原包、全资产、尾包、正常退出和源稳定性独立验收；不支持重学、再分配、再施法或扩大生命容差。

精确源码 SHA 见 `sources-sha256.json`；纯检查摘要见 `checks.json`。
