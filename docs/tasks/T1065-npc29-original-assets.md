# T1065 · 已见 NPC29 普通原外观有限实现

2026-12-10；独占树 `/Users/jun/.codex/worktrees/t1065/lrmm-web`，分支 `codex/t1065-npc29-original-assets`，基线 `7907c63341b79e1e24dcc6d065136830cc78035b`。实际根、分支、HEAD和clean初态已核；目录链唯一 `/Users/jun/.codex/AGENTS.md` 为空，任务目录没有额外AGENTS。已读T1065合同、CURRENT/ARCHITECTURE有效索引、CONTRACTS当前索引及T203/204普通NPC资源契约、T1055任务和普通builder链。宽文档输出曾截断，必要材料已定向补读。

## 实现边界

`tools/build_npc_assets.py`仅新增VERIFIED[29]精确原源登记及ART_TEXT_LAYOUTS[29]=(2,6,[7]*7,[],1)。原N0029为type2，初次只读解析因不在精确布局表而拒绝；root已明确批准这个布局登记，覆盖原合同“只VERIFIED”的窄限制。沿用既有解析机制、普通RGBA编译、INA时间线、锚点与发布行为，不修改任何服务许可。

新增`tests/assets/test_npc29_assets.py`七项，旧`test_npc_assets.py`和`test_npc_asset_mapping.py`仅将29加入精确集合。五份交付文件以外无源码变更。全部本任务生成资源、检查、临时文件仅存独占`var/t1065-assets`和`var/t1065-checks`，不写主web缓存/manifest。原客户端只读，主库.venv只作解释器；没有读取凭据/本地配置或进行HTTP/SSH、进程管理、实服操作。

## 原源与普通渲染

客户端根：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端`。

|文件|字节数|SHA256|
|---|---:|---|
|MixMaster.exe|1306624|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|data/script/N0029.sct|406|ffb53debce90dd7b0d854c13939fb9210d59e19236f20ae2757517a827b25c33|
|data/sprite/np010.ina|1680|e60da265329cb39ac663bedf084841c6d21b630ff17c124b4ec1710312d3f962|
|data/sprite/np010.an|23590|b5fe9573734862740870dbb4208dc843281e05538fd071c592377bef713ace2e|

SCT首行`29\t防具商人\t10\t5\t0\t2\t6`，其后六正文、一`买@卖`菜单，七条均为七列且后六列空。登记只为外观元数据，不表示商店业务已开放。

原INA仅action0/direction0、单layer0、bank0/stride4，全部原事件−1、flags32、rotation0、aux0，无镜像/额外层。完整16步帧序列`[0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3]`，偏移496..1606间隔74。AN四帧(x,y,w,h)为前三帧(-13,-84,34,93)、第四帧(-13,-84,35,93)，不透明像素数2267/2279/2267/2255。完整INA及各帧源像素SHA保存在`var/t1065-checks/source-inspection.json`。

生成透明RGBA图集143×93、13914B，SHA256 `cd20a2ee45800b0f56ff2136801c0775233b1efd8a43634316c206fcab197875`。每一源像素由独立`research_core_icons.pixels`解码逐字对照，透明/不透明数量、原边界、dx=x/dy=y−7、anchor=(−x,7−y)全部核对。四帧图集已目视。每步50ms，16步后回首帧停3000ms，总3800ms，独立25ms counter/deadline模型核三周期及边界。

## 有限验证与旧输出保护

32项全部通过，无失败、错误或跳过：NPC29新7、NPC300旧6、通用NPC旧10、纯mapping9。包括精确源大小/SHA、普通像素/透明/锚点/时序、每份原源缺失或漂移、越界帧在发布前拒绝、畸形或未审核SCT布局、独立namespace和manifest。测试没有扩大为全套运行。

基线builder快照`var/t1065-checks/baseline-build_npc_assets.py` SHA256 `c924c1c4dd2bbd308c911be7c5ad5e56e7bed30bae098d246fcb9ee8d37e5a72`。旧builder完整默认39与新builder显式旧39选择，全部42个文件（39PNG、JSON、JS、validation）逐字相同；既比较size/SHA也直接比较文件bytes。新默认全40中，全部旧39PNG和移除29后的旧actor JSON序列化仍逐字相同。全40新增的完整catalog/validation如实变化，不称其整体未变。构建后所有manifest原源SHA重新核同。

原测试方法未修改运行逻辑；验证脚本仅重定向旧测试硬编码ROOT至独占checks，并将TemporaryDirectory改为保留目录，故测试成功后产物也保留。新29专项仅写本任务assets。日志与细项见`var/t1065-checks/run001/verify.log`、`result.json`、`regression.json`。`git diff --check`通过。

复现（在本任务树，显式原客户端，不读取本地配置）：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t1065-checks/verify.py
```

脚本使用已保存基线builder，每次新建runNNN目录，重建旧39、新旧选择39、全40并执行32项。单独29生成：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir var/t1065-assets/test29 --resource 29
```

## 保留材料与交付

- `var/t1065-assets/baseline39`：修改前原builder39输出；`run001/baseline39`：快照复现；`run001/current39`：新builder旧选择；`run001/current40`：全40待root审查接入；`test29`：独立NPC29包。
- `var/t1065-checks`：原源完整核验、基线builder/选择、可复现verify.py、全部日志和旧测试产物、逐文件回归及完整inventory。`inventory.py`可重新生成size/SHA清单；清单覆盖两任务var目录内全部文件及五份交付源码，清单自身不自引用，其SHA在最终交付记录。
- 初次mkdir因sandbox拒绝，随后经审批仅写独占树；初次未登记布局解析的明确拒绝按修改前同调用复现留档。两个错误文件名只读查找及宽文档截断见inspection-notes；未由此修改源或构建虚假成功。所有失败、独有产物、分支和工作树继续保留，等待root核审、顺序集成与后续归档。

本任务只证明静态原源、普通编译与有限离线回归。当前正常页面放置与共享缓存由root集成；Windows显示模式/初相、实际商店服务不在本任务验收内，外观登记不增加业务许可。
