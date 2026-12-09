# T929 · 自有543宠物原图接入

共同基线由root派发精确提交。arlen当前口袋有三只543/Lv200/state0；T926已接该宠19lv7玩家入口，T928正独立准备正常换宠与一次真实施放。现GAMEPLAY_ASSETS没有543，须补原版基础演员，不能以其它物种或技能特效代替。

必读README、CURRENT、CONTRACTS、T910任务与tests/assets/test_current_pet_assets.py、tools/build_gameplay_assets.py、docs/evidence/t919-pet15-actual01/report.json中的543必要字段。研究只限monster.sct→543的AN/INA；确认SCT映射、输入hash、六动作/八方向/层/翻转/空帧/事件及SCT附加effect。复用现builder，新增明确543注册/来源及窄资源测试，原图逐像素/锚点/clip全引用核对，相关旧资源检查。特殊效果或动作声音列欠项；本任务不实现19特效或公共renderer。

文件归属：tools/build_gameplay_assets.py、新tests/assets/test_pet543_assets.py、docs/research/t929-pet543-base-art.md、本任务、自有var/t929。禁止其它公共代码、原资料、主缓存/配置/网关/游戏/API/SQL/Chrome/网络/进程操作。独占output-dir，只导出543；不得覆盖主gameplay-assets.js。root后续合并单条及PNG并核旧44演员保持。

输出独立包、源码/产物hash、复现命令、全部独有var清单、提交与检查结果；缺原源如实skip。提交后停止待root有限验收/集成，离线资源不等于实服或Windows视觉验收。无账号操作权。

## 有限交付 · 2026-12-09

543→mh124实为普通mh124+marked mh248双层（非SCT附加effect，SCT该项0）；原方向层序变化、action4非零raw_aux、action5隐藏末步无法由现单层builder忠实导出。已向root报告并按其明确回复收束固定来源、完整INA/原AN帧审计与拒绝发布测试，不扩大decoder/renderer，不让显示特殊分支阻塞19正常功能。

原普通145帧/21空帧，marked340帧/72空帧与1,349,088像素、keep0..30；48clips/1000步、1984可见层引用均合法且不引用空帧，16隐藏引用。声音175未播放。新增3专项实际原源通过（零skip）；明确拒绝543双层并在输出目录创建前停止。builder、旧44演员、主缓存未改；没有可发布543包，不标基础演员或实服/Windows视觉完成。

完整源pins、有限复用判断、后续最小接口建议、复现和全部六个独有var材料见[来源审计](../research/t929-pet543-base-art.md)。首次审计空帧假设失败日志已保留。提交后停止等待root有限审查、归档与安全清理。
