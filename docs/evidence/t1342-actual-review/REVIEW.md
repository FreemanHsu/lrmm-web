# T1342 · 普通 881 首次实际独立验收

结论：T1337 acquire01 与 prepared01 的有限实际流程独立核验通过，未发现本范围缺口。原 status 均为 observed/refined 待根审，errors 空，无 failure；没有制造失败或改写原报告。实际动作由 root 完成，本审查只读原证并离线重建，不曾登录、调用 HTTP/SQL、浏览器、进程或服务。

## 源码与证据归属

两阶段加载/执行提交均为 `e88a4b8c539d729c4a2c74441ef9b9feb84c9486`。取得完整执行源 tar 恰621成员，prepared恰625成员，逐成员路径、数量、文件类型和SHA与原报告一致；两阶段各597 tracked源逐一对实际提交Git blob，余24/28份独占/证据源逐SHA核同。原report/raw gzip、根审、runtime、active/released租约和offline归档与var原件逐字相同，源和输入末尾重核未变。

取得tar SHA `08c1b0596523e8b84f1145ae5b9ef6900e8144cdd1c594f4f3f2dd4564f8c84b`；prepared tar SHA `2d88a191b0181ca287bc98034e9ec76d0821c09631b29b4b66acfc8d456c2504`。只复用T1326有限审查方法，全部实际epoch/slot/原包/来源/金额重新从本批读取并核验；没有套用旧880验收结论。

## 取得 actual842 → offline843

35原包、74份在线完整快照（步骤/写前/资产观察/交易前后）独立通过。四个真实9C逐个解码并与两商人初次预览及重新开店目录匹配：NPC33普通201×1/2500GP，NPC57普通881×1/5000000GP；每笔85→BE原顺序，独立OrdinaryPurchase重建pending→confirmed，完整收据及五个实际SSE顺序点核同。两次取消未发送9D；13个POST全200，只有login/select、四开四关、两买和logout，无移动/回城/强化/恢复。

新物品实际首空为201槽24与881槽25，均完整普通八字段；两request ID不同。GP4149072335→4149069835→4144069835，精确5002500；旧五201槽19–23的2/4/8/16/32一级、其它库存/装备、八宠decoded与原120B、九timer、主人全投影/经济/任务/effects/budget均保持。取得同entry九duration未变。

从T1318 actual839最后完整快照及其原68，独立重做839→842 fresh映射、原close空尾和HP/MP floor；与本报告封存映射全同。使用原真实clock/在线区间与既有timer界限，未将离线总时长当通配许可。正常关闭为last_close842三角色complete，offline843与独立后像/released一致。

## 唯一 prepared actual844 → recovered845 → offline846

57原包、31份在线完整快照独立通过。fresh逐项核取得两笔完整普通记录，唯一施用body选择材料25/目标24。真实RX依次为：

`851900` → `c4010018` → `851801c90001004001000000000000`

即881末件槽25清空、kind0/result1/目标24、201槽24完整option64/level1。真实EquipmentEnchant重放结果与封存public、两inventory_delta/operation SSE、完整前后资产一致。唯一C3由实际POST、zone:send:195计数及这三RX/SSE共同支持；RX日志没有outbound C3，不能称捕获其发送字节，模型局部sequence也不是wire序号。

取消零POST；硬刷新同844保留同一confirmed收据、send195仍1。全程5POST全200，仅login/select/enchant/resync/logout。唯一完成态恢复证明原844 login/manager/zone正常关闭并接受新845；新entry完整66/8×67/68等独立重建，旧operation清空且send计数仅100/105各1，无补ACK或重复施用。

845八宠原120B与844逐字相同（96..99亦无差异）；其余decoded全量保护。九timer中六个type2减少10、三个type1减少9；两实际68间隔9.91614970779419秒，分别受既有原时界核验，未扩大容差。两阶段均无BD、末完整快照后原包尾为空，主人完整66投影保持HP39543/MP915，GP4144069835。五旧201、8593×93、876×9、1018×93、1027×86等原记录保持；最终881槽25为空、目标24为64/1。

正常关闭last_close845三角色complete，offline846的world/pending空、连接/地图/hand-off全关；报告末SSE phase/offline、独立offline-after与released一致。业务600秒、真整数预算、认证/源/lease/runtime指纹和原发送计数均逐阶段核同。

## 离线复核与限制

原SSE仅从每阶段认证offset到实际terminal bridge clock有限读取，取得3,870,397 bytes/39选中事件，prepared7,691,866 bytes/59选中事件，原范围SHA与末event ID保存；没有跨入后来操作。全部有限脚本首轮通过，无探针错误。两个真实fresh映射、每个完整快照的发送预算及归档原件末尾重核通过；详细事实在audit.json与两mapping-and-bounds.json，执行日志和源指纹保留。

本结论是对 root 已发生的有限正常取得/一次881→201/刷新/恢复/退出的离线独立验收；不是本审查执行实服，也不是SQL所选保存。后续root单次保存需另独占绑定真实后像；serial没有wire前像。本次不证明智慧/幸运收益、5910、真实拒绝/异常、活动宠HP/MP回退修复、原Windows音画、多浏览器或长期/全量保存。完成停止，不重演任何业务。
