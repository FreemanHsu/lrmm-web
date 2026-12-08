# T701 · 回避1–3级原表现

基线 `bd72849`，隔离分支 `codex/t701-effect-presentation-family`。root确认本批收束为有完整共用证据的回避1–3级，优先补齐T699真实可用的2级；其余等级和技能表现单列欠项。本任务无网络、实服、SQL、Chrome、端口、配置或共享缓存写入。

## 交付

`web/self-evasion-presentation.js` 接受新入口 `self_effect` 的精确 `(skill,level,cost,effect)=(1,1,7,1)/(1,2,12,1)/(1,3,18,1)`；仍须当前context/epoch、本人target、confirmed、真实MP/99/45三证标志、result1、非旧会话、合法唯一request_id与足够MP。旧 `self_evasion` 仍限定1lv1。未知等级、4–7级、其他技能、错误费用/效果、历史或部分结果均不播放，也不消耗该request_id。

使用原T447包，仍声明原包skill1/level1/profile/schema，**没有改写资产元数据或放宽资源验证**。2/3级通过原script映射复用该包；构造器、global、调用接口、资产URL、RGB565 OR/u16算术、25ms时间、1025ms清理、750ms角色动作、移动取消姿态、音频异步截止及自然播完、去重、历史恢复不重播全部保留。视觉计时不修改权威45/66效果或MP。无需重建或复制生产缓存，也不改公共index/world-player/gateway。

## 原证与有限结论

`docs/evidence/t701-evasion-level-presentation.json` 保存原客户端SHA、四个候选skillinfo行、24个有界spl脚本完整解密行及原加密文件SHA、七个T447机器码窗口/字节/SHA与本次objdump解释、两个排除资源的INA摘要。T447旧证据自身SHA绑定；未重新研究像素算术或完整技能引擎。

- `424d66` 以skill×0xc8定位skillinfo记录，`424dbe–424deb` 将七个脚本ID写入记录+0x1c。`41aab7–41aaf4` 以 `0xd2cb8c + 4*(skill*50+level)` 取得该等级脚本，再以script×0x278定位效果配置。对skill1，lv1/2/3分别是spl100/101/102，并非忽略level。
- 99本人角色分支调用 `41bd90` 取所学等级；此函数遍历本人已学skill记录，返回匹配记录的level。level不是99包里可臆造的新字段。沿T447原99入口及T699已实测2级收据，不新增另一套协议推断。
- spl100/101/102头部字段1–10、后续全部六槽字段及描述逐项相同；仅脚本ID、MP、SP阈值和cooldown不同。原字段装载证据沿T447 `436d2a`/`436e6a`；三者都单一启用槽、ef413/action0、target附着、pass1、offset0、threshold2、stationary0、sound88。成本7/12/18同时对照T692精确profile，effect1来自该已核机制；不把客户端脚本当服务端权限。
- `41ac7c` 是skill编号的unsigned `skill-2` 分支，不按等级选动作；skill1始终默认到 `41aee7`，创建该脚本效果后调用角色action3。原self方向0、type0当前装备层动作沿T447，未扩大角色类型或任意目标。sound88沿原文件名0088.wav，不误用Sound表的映射值100。
- 回避4/5级明确映射ef250：INA8帧/16步；6/7级映射ef240：INA四个enabled层、action0共40步及另action2。均不能复用ef413。其他候选2强击、3反击、7遮蔽的脚本槽/资源也与本包不同，其中强击低等级有多阶段槽；后端同机制不证明表现相同。本批不扩新效果引擎，未标这些项已支持。

## 验证与交接

以下均通过，未跑全套经济、Chrome或新增真实施放：

```sh
node tests/js/test_self_evasion_presentation.js /Users/jun/Repos/lrmm-web/web/evasion/evasion-assets.js
python3 -B tools/research_evasion_levels.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
python3 -B tools/research_evasion_presentation.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
```

JS 24组含原既有契约、新3级精确费用/类型/三证门禁、2/3级与1级每25ms逐tick图像/姿态一致、移动取消、声音与恢复隔离；只读原包SHA固定 `8d768d4b2eeb87568fe168e7db8ce3815fea30bddbf74f8c4b335a86059e44d0`，三个等级均核原空帧、溢出像素、最后可见帧与清理。原件复验通过24脚本/skillinfo、七机器码窗口与两个排除INA；原T447 full-source也通过，旧图帧/声音/时间摘要原样。新工具不带`--client-root`时可做archive-only复验，不将其标为原件验证。

尚未验证：本补丁实际浏览器播放及新的实服2级视觉/听音、原Windows对照、3级真实施放、回避4–7级及其他技能表现、其他actor类型、非零99数值表现。T699实际三证与真实45结束可复用为root浏览器回放输入，但回放须明确标注，不能冒充新实服。原版result1/value0的数字边界沿T447/T692，不扩到未知数值。

没有独有var产物，没有构建新资产；必要证据和复现工具全部入Git。首次证据文件写入被worktree目录沙箱拒绝，随后按已授权隔离路径通过工具审批写入；没有产品/原件测试失败或权限外写入。提交后停工，root统一审查集成与浏览器回放；里程碑验收后按既有实际集成/补丁等价、停止使用、无未保存成果与必要归档规则清理任务树/临时分支，不改main或对外推送。
