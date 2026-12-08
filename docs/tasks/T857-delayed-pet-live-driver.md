# T857 · 延时普通宠药有限实服驱动（仅离线交付）

状态：实现与离线专项完成；本任务未执行实服、Chrome、账号、进程、SQL或配置加载。基线 `7abed9c`，工作树 `t857/lrmm-web`，root保有唯一外部操作权。只改原驱动、新离线测试及本记录；没有修改公共接线或共享状态文件。

在 `tests/browser/test_pet_stat_item_live.py` 增加可选 `--delayed`，旧3704流程保留。新模式限自有slot2 `1707120702`，fresh地图057且无活动宠，现有普通4376槽19×1，严格不购买或替代。fresh全资产为唯一运行基线；T852归档只用于离线夹具，不把旧GP/HP/MP强制写入新状态。目标口袋0资源269、lv16、正常存活、有MP空间；5/116、5/33仅是历史观察。

正常PetUI召唤到active0，核当前完整收据与实际有序8F/BC；正常宠药预览/取消（零POST）/确认一次，核源85清空与同代目标MP BD双证。85/BD任意顺序接受；收据epoch不假定存在，绑定外层epoch、request_id、item、target、pet_before与profile。MP值受原20点效果及自然回复上界约束，报告不把重叠回复说成独立+20测量。现GameplayUI.event旁听保留original处理；snapshot或SSE任一个正同ID remaining可证明登记，错过取样只报partial，绝不再用药。

确认成功后正常召回原首空pocket0，再 `/resync`、正常下线、fresh roster重登核资产、最后正常下线。HTTP固定10次；zone每入图仅64/69，首入图额外8D/84/8C各一次。无move、combat、NPC、purchase或其他用药。召唤/用药/召回unknown或epoch变化立即停止后续动作，不重试；最外层只可正常退出。已发logout若结果不明不再发第二次。业务等待12秒、UI间隔等待5秒、入图40秒、恢复60秒，均有界。

全部阶段snapshot及资产diff保留。除目标HP/MP和已授权槽位迁移/4376清空，GP、主人全stats（含MP）、非目标宠、装备、技能、任务、44合成技巧严格一致；不一致停止。目标HP/MP每阶段单列，任何下降加入partial原因；恢复/重登若不同于确认召回值，保留T747类保存欠项，不声称完整保存通过。公开原包证明与导出过滤私密98，不新增认证记录。

## 离线验证

- 新8项专项通过：fresh目标/库存反例、严格指令预算、源清空85+目标MP BD反序及错误目标/属性/epoch反例、召唤8F→BC顺序、完整资产差异保留/非目标拒绝/HPMP下降partial、正间隔与98过滤、T676/T679公开请求字段和实际8F/BC复用、unknown召唤/用药后无继续或重试。
- 旧3704两项专项通过；`--help`只读通过；Python AST与`git diff --check`通过。
- 第一次新专项夹具把空85写为4字节，解析器拒绝tail；改为原格式3字节后通过。此为夹具错误，未放宽产品或证据要求，无实际写入。
- 未运行默认全量、Chrome集成或新增实服，未验真实4376宠效果、拒绝/中断、共享延时实服样本及持久化；由root接线集成后按有限流程执行。没有Windows或新配置研究结论。

## 运行接口与交接

root实际授权执行时使用原驱动 `--execute --delayed --output var/t857-delayed-pet-actualNN --gateway-pid PID`；输出必须全新、直接位于var。不可与旧 `--normal-logout-first` 合用。继承OwnedSession源hash、单次POST arming、当前完整body与截图/原包保存，不派生harness。

本任务未创建var、缓存、服务、后台进程或实服产物。唯一临时拼接文件在 `/tmp/t857-delayed-code.txt`，最终内容均在提交内，不是必要证据。任务提交后停止；root验收集成后可安全清理任务树/临时分支，不存在仅存var的独有材料。

## Root实际有限验收
源3f02ca7b，actual01 observed_confirmed_finite_scope，无partial/错误。233源码/73raw/10HTTP根审；463单8D、84、8C，原8F→BC与53→8E→67，BD00MP6→26和源19清空，快照间隔93ms。464恢复/466重登口袋0 HP6/MP26、GP771112、全部其他资产与44保持；467正常退出。root停止自有91543/91542，五端口核空、lease released。未新SQL/Windows，不解决T747直接恢复回退；见t857-root-acceptance及actual01归档。
