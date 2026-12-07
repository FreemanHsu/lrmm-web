# 当前任务与运行状态

完整复现1707原客户端、长期可用猎人MM网页客户端；整体未完成，不报百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。上批历史 tasks/T543-551-current-history.md，旧宠物历史T538-542-current-history.md。

## 授权、代码与操作权

主库 /Users/jun/Repos/lrmm-web，codex/1707-complete-client；main143063a保留，无远程；HEAD以Git为准。不迁移、不重置、不推送。root唯一实服/API/SQL/浏览器/进程/缓存执行者，短期agent离线。用户已授权所有测试服虚拟资产使用；仍不现实付费、不删除/重置存档、不写DB/服务端规则/GM、不影响无关玩家、不公开服务。按完整可玩流程推进，已有可靠证据复用，只有具体未知阻碍闭环才深挖。

## 当前实际运行与资产：offline151

T552第一次真实Chrome已入150，原66确认057/[94,98]，未发送移动、仓库打开、取款或购买。工具复用T550 NAV仅搜NPC3..6格候选，在原有界区域找不到仓库路线；失败不属服务端拒绝，根离线回放已定位。normalclose150/offline151/retry0、zerozone，registry151ready。完整失败保留evidence/t552-ordinary-purchase-live-01与t552-root-failure-review-01，当前前态evidence/t552-offline-final-state-01.json。source db968ec391e7b503eec97898dcbb3b376f32e5fa，159来源/145受管理字节根核。driver41825 exit1；已验证离线后SIGTERM自有gateway18685、wrapper50727 exit143、SSH18684自动释放，五端口free，lease released。无HTTP网关/在线角色/SQL连接。T550149/148仅历史，不当下一前态。

slot2 1707120702：148新66确认保存位置057/[81,92]，后有真实75：81,92→93,97，93,97→94,98。最后是服务器运动起点93,97/目标94,98；不宣称已保存94,98，下一新66确认。lv6/HP22/MP15/GP9100/storedGP4199999900，总4200009000；free24/SP1、技能1lv1/已分4；原12槽：8326×1、8593×99、8115×10、5904/5905/5906/5907各1、5908×2（两槽）、5909×2（两槽）、5910×1；首空12。六口袋宠0..5（宠5 resource278/lv35/variant1）、无出战宠/装备/任务。全部未因目录/移动发生非位置变化。完整最新public见t550-shop90-catalog-01/report.json的before_normal_close.state；最后完整warehouse为空来自T539，不冒称T550重开仓库。

最近永久宠物serial实证T541/e7c89f9：六口袋/空库，宠5 serial7716543578150952972由T538库0回口袋5，余五与全部六唯一serial集合/角色serial保持。T550未新SQL。arlen1707 slot0最后120/111/[144,127]/GP4169224835；slot1旧复活/806购买已执行，仅历史，未重复操作。不重发旧经济UUID、不补偿存入100GP。

## 已验子范围及未验边界

宠物普通仓库：T531正常存取双证、刷新显示42afc89/T526 Chrome回放；T535目的单证存入断线→141恢复/T537独审/T538存档连续性；T539目的67单证取回→144恢复/T540独审/T541最终存档serial回迁，均有限验收。旧receipt仍unconfirmed，不由重登/SQL补ACK；其它宠物机制/实际拒绝仍待，不称完整仓库或客户端完成。

普通购买通用实现：T54325192ec→901b363纯模型/codec/profile；T544795f1e4→48936ce数量UI；root282988b会话/HTTP连接。真实当前9C/可信profile/数量/u32金额/完整背包/双证/同归属隔离/未知不重发；支持单行普通零附加字段，非100税/零价/随机时效/特殊生成/多行仍明确未开放。T549独审无阻断，追加原UI缺口经T551/d56091f修正：mode0单行也必须至少1空槽，UI与HTTP锁内均拒绝满袋，纯模型仍表达服务端满袋可合堆能力。

当前provider806和3704（662c722）。3704资格来自T066原逻辑、T548一次实际SQL22字段type2/max999/price10000/restrict262其余生成相关0，以及T550实际NPC90/index16/44行目录、slot14/base5000/tax100；后续报价/slot必须重新取实际9C，绝不硬编码。尚未真实购买3704或quantity>1；旧806实据不冒充新通用验收。

真实移动/目录：T546第一次旧起点规划反向短目标导致第二72无75确认，production超时、正常offline147，0个9B/交易，失败完整保留t546-shop90-catalog-01及root-failure-review。T550修探针使用现有导航/时钟仅规划节流、避开上一段路径；新148恢复位置与两次匹配75、单9B/完整9C、资产保护/正常149通过，146源/current/Git及原包根核t550-root-verification。未认定第一次超时的服务端根因，不改生产移动规则，不把估算当到达。

## 回归

root282988b默认4560 Python/147.529s+全部Node/资源/地图轨迹通过无skip；首次唯一旧合成错误槽79样本按原首空5修正，失败原日志保留。T551后相关143购买Python/48JS，3704provider后144购买Python通过；T550 root19专项通过。T547实际Chrome159离线03在d56091f上通过：真实面板数量/总价/取消/一次提交/unknown仅refresh/原空槽门禁，API0、全部交易和收据显式合成；不等于实服成交或原Windows视觉验收。每报告保留自己代码/工作树指纹，不将旧默认称全套当前重新跑。

## 活跃任务与下一步

T552 /Users/jun/.codex/worktrees/t552/lrmm-web，codex/t552-ordinary-purchase-live，base662c722：离线准备实际Chrome正常流程driver/unit/task，root审查后启动自己的新网关18800并执行；agent无外部操作权。首次交付bccd761→db968ec已集成，10项root专项通过；root实际01零经济失败后，agent在同三文件修候选范围至服务16格以内，并将before/entry/final epoch参数化。下一newgateway应fresh151/retry0/last_close=null，历史T550149/148与当前T552151/150分开。

有条件计划（T552修复待集成）：按当前151启动新152登录slot2，现有地图通过真实移动靠仓库84及商人90；普通玩家面板一次取出仓库金币10000供测试（P9100→19100/S4199999900→4199989900），真实目录确认后一次3704数量2（预计10000GP，P→9100，新槽12×2），本地取消零POST、真实双证/刷新不重发、正常offline153。全部旧物品/六宠/装备/成长/任务保护，结果不明停止经济，不重发/不补偿。上述尚未执行。随后单证购买恢复及必要存档核对，各自待实际前态后组织，不pin未来结果。

## 里程碑清理

每里程碑核子任务停止、成果验收集成、完整binary patch等价及精确独有提交集、无未保存/独有产物；归档必要var及verified bundle再清树/临时分支/附件。保留main、当前主集成、用户分支、活跃/待验任务，不仅按祖先关系删cherry-pick、不重写历史。

T539/T541两树已清，t539-541-worktree-cleanup。最新商店实现+实际目录恢复子里程碑清T543/T544/T546/T550四树/四临时分支/附件，evidence/t543-550-worktree-cleanup.json与var/milestone-archives/t543-550/accepted-task-branches.bundle；首次失败/成功/Chrome原件已归档。接下来只保留主库和活跃T552任务树；这些清理不代表真实数量成交或整个客户端完成。
