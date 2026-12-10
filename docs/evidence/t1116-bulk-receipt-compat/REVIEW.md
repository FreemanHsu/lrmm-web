# T1116 有限跨层收据兼容检查

发现1处具体不兼容，其余范围通过。未改主库、未运行浏览器/HTTP/服务/实服；本任务只离线使用现有模型测试夹具和真实UI方法。

## 方法与范围

`generate.py`直接复用已集成 `PetReviveAllIntentTests.setUp/prepare/observe`，由实际PetLifecycle和PetReviveAllIntent产生每步`.public()`；没有重新手拼目标收据。`check.js`加载冻结的真实PetReviveAllUI，依次调用validOperation/applyOperation，核接受与UI当前值严格等于模型值。19条序列、64个快照：pending、BE-only/timeout、一对/全部confirmed、非前缀partial、零费独立BE/缺第二BE、1023/1025/2048/2612异额、A4无BE、非候选活宠/空槽A4、余额增加、超总界、第二不同BE、隐藏金币缺口、重复/倒序A4、静默与终态冻结。

## 不兼容及最小修复

`second-different-BE`：初始gold10000；BE8976建立pending_gold(sequence5,before10000,after8976)；无A4又来BE7952。真实模型置global conflict，`observed_gold=7952`，同时原样保留第一笔`pending_gold.gold_after=8976`，不将第二笔覆盖或伪配槽。targets都not_observed。

当前UI validOperation要求pending_gold.gold_after恒等于observed_gold，拒绝此合法conflict，applyOperation返回false，UI仍停在上一pending。原完整模型输出在incompatible-sequence.json；result-01.json和check-01.log保留失败。

最小建议：仅当 `op.status !== 'conflict'` 时要求两者相等。仍严格校pending_gold键/序号/u32，以及整个原请求固定头、目标集合/费用和单向进度。conflict终态只展示原事实且维持busy，不解锁、不声称目标成功。未在主库实施。

`check-candidate.js`只在内存对冻结UI这一条件作上述修改，重新消费同一64个真实模型快照，全部接受且逐值吻合（包括终态冻结）。这是候选修复窄验证，不替root代码修改或回归。

## 指纹与复现

运行 `.venv/bin/python -B /private/tmp/t1116-bulk-receipt-compat/generate.py` 后用 `node .../check.js`；候选同目录check-candidate.js。输入含模型/fixture/lifecycle/provider/UI六份SHA，结束逐份重核见end-sha256.json。冻结UI用于原失败复现；重新generate会使用执行时当前主库，应先核input-sha256。

本次结束源码核验：六份完全不变。

冻结UI SHA256：`83267589312a7cd4b549daf3f0fe6e0f993adb9d88d1a914caf9cf3e850b2e93`
