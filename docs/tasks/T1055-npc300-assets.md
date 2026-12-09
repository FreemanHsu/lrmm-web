# T1055 · NPC300普通原外观有限实现

2026-12-10；独立工作树 `/Users/jun/.codex/worktrees/t1055/lrmm-web`，分支 `codex/t1055-npc300-assets`，共同基线 `f7194d2c2dcbdc16d7eb7338e47f19700d2bb5d4`。实际根、HEAD与clean初态已核；沿目录链及工具/测试/文档目录没有AGENTS.md。遵循T1054的T1055段、T1053、T817、ARCHITECTURE和当前CONTRACTS。子任务交付待root集成验收。

## 变更与范围

`tools/build_npc_assets.py`只增加VERIFIED[300]登记：N0300→卡勒尼/np073/type51。解析、普通RGB555像素转换、INA时间线、脚点偏移与发布逻辑原样复用。新增 `tests/assets/test_npc300_assets.py` 六项原资源专项；既有 `test_npc_assets.py` 和 `test_npc_asset_mapping.py` 仅将300加入精确许可集合。没有服务/任务/地图/其它NPC行为修改。

所有构建与检查产物仅写本树 `var/t1055-assets/`、`var/t1055-checks/`，没有修改共享web缓存或manifest；主库.venv只作解释器。原客户端只读，没有读取凭据、网络/HTTP/SSH、游戏操作或进程管理。

## 原源与静态结果

唯一客户端根：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端`；三源与T1053现场核同。

|原文件|字节数|SHA256|
|---|---:|---|
|MixMaster.exe|1306624|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|data/script/N0300.sct|24|6c550d5142c1423a446a998a76aef94d872dd064853cbc5dd1ffde18491ac3cb|
|data/sprite/np073.ina|1828|ade2d146e2dbb0b8023c526de98e37289dcaa0ee2eb9f228a446f441bcd6b7e4|
|data/sprite/np073.an|50260|3b8c5cc4c060bed117c4302612467302411d4db474b6d8c191e0fdd8387a607c|

SCT解码唯一行 `300\t卡勒尼\t73\t5\t0\t51\t0`。INA仅action0/direction0、单layer0无镜像/事件/额外位移；18步原帧序列为 `[0,1,2,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5]`。6帧源(x,y,w,h)分别为(-42,-67,88,85)、(-42,-67,88,85)、(-44,-62,90,80)、(-45,-59,91,77)、(-44,-62,90,80)、(-42,-67,88,85)。不透明像素数3572/3571/3537/3511/3528/3572。

生成545×85透明图集，全部RGBA像素与独立 `research_core_icons.pixels` 解码逐字比对；透明像素及六帧原bounds、dx=x/dy=y−7、anchor=(−x,7−y)全部通过。第0/5帧像素相同但保留两个原帧身份。18×50ms后回首帧停3000ms，总3900ms；独立25ms counter/deadline模型核三周期及边界。肉眼检查六帧图集完成。具体INA与每帧源像素SHA见 `source-inspection.json`。

## 验证

28项全过：新300六项、003原NPC三项、纯mapping九项、旧通用NPC十项。涵盖每份原源缺失/漂移、越界帧时发布前拒绝、精确namespace/manifest、普通像素/锚点与节奏。旧测试硬编码临时目录只由独立验证脚本重定向到本任务checks；既有测试方法未改行为。

基线原builder快照 `baseline-build_npc_assets.py` SHA `3628b33bb2fd67195b4fb1ab477f33c3976e53c3c8e1858d34c42e6266cf63e2`，与T1053一致。用原builder构建baseline38，再用新builder显式选择旧38构建current38，41个输出文件（38PNG、JSON、JS、validation）全逐字相同。默认新全39构建current39中，旧38PNG及删除300后的旧actor JSON序列化也逐字相同；不把增加条目的完整manifest称为未变。详细逐文件SHA与大小保存在 `regression.json`。

复现（在本任务根，无本地配置依赖）：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t1055-checks/verify.py
```

该脚本使用保存的基线builder，可重建三组资源并执行全部28项。单300构建命令：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir var/t1055-assets/test300 --resource 300
```

`git diff --check`通过。初次受sandbox限制不能创建本工作树var目录，未发布输出；申请执行已授权的独占目录写入后完成。一次编辑脚本的定位断言同时匹配MARKED_VERIFIED而提前退出，未修改文件；随后使用完整行锚定成功。首次18项检查全过，补完旧38回归与旧10项后28项全过。宽文档输出曾被截断，必要合同与代码随后定向读取，不据截断作结论。

## 交付与欠项

- `var/t1055-assets/baseline38/`：旧builder完整输出；`current38/`：新builder旧选择完整输出；`current39/`：root可接的全39输出；`test300/`：独立300输出。
- `var/t1055-checks/`：原源/帧报告、基线builder、可重现verify.py、regression.json、28项日志和完整inventory.json。inventory逐文件列size/SHA，含所有独占var文件与交付源码；清单自身SHA由最终交付单独记录以避免自引用。
- 保留工作树、分支与全部独有产物供root审查归档，不做清理。原始资源仍为只读客户端来源，不用生成替代图。

仅证明静态源/普通资源构建。当前113可见NPC300、正常页面加载/放置、原Windows显示模式/相位与实服任务服务均未由本任务验收；服务许可不因图集登记而扩大。共享缓存和正常页由root顺序集成。

## Root有限集成验收

源提交270458ea已顺序集成为3fed5922。root核138独有文件大小/SHA及旧38演员/图集相等，复制四份共享缓存并更新manifest，当前272项。根验新六项通过；正常离线页面四项通过，browser03原NPC与主人分离可见，根目视已核。browser01历史fixture缺entry_generation的原失败保留，02通过但位置重叠，03只调整合成位置。截图明确标注合成位置/无实服服务，不能代表当前NPC出生、任务流程或Windows对照。证据见docs/evidence/t1055-root；工作树及全部产物保留至服务里程碑归档。
