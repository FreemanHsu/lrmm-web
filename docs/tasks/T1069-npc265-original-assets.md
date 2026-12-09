# T1069 · 实际实体5:29对应NPC265普通原外观

2026-12-10；追加于保留的独占树`/Users/jun/.codex/worktrees/t1065/lrmm-web`、分支`codex/t1065-npc29-original-assets`，本次基线`73e3eae2445a4a534ac63b9cf5acbbbd325f5a43`。开始时根/分支/HEAD与clean状态已核，沿用T1065已核AGENTS及普通资源合同。root明确授权本次有限265映射和独立测试/任务文档，原T1065成果、清单、工作树继续保留。

## 身份纠正与范围

root指出此前截图将实体ID29误读为资源29。本次独立读取主库`docs/evidence/t1064-loading01/report.json`，其steps中的fresh_entry与final_assets均为kind5/id29/key`5:29`、resource265、cell`[88,131]`。证据源SHA与两处原实体摘录见`var/t1069-checks/actual-entity-identity.json`。这里只读取既有记录，没有新登录/游戏交互。

T1065的NPC29→np010/防具商人是有效的独立静态资源覆盖，仍保留；它不证明057占位修复，旧T1065标题或“已见”描述不能替代本次资源身份纠正。本次新增的是NPC265→np012/阿弗莱德，不能将实体键`5:29`作为资源catalog键。

`tools/build_npc_assets.py`仅新增VERIFIED[265]精确三源映射。N0265是普通type51/body0，无需ART_TEXT_LAYOUTS登记或解析机制变更。新增`tests/assets/test_npc265_assets.py`七项，既有`test_npc_assets.py`、`test_npc_asset_mapping.py`仅将265加入精确集合。没有服务、协议、地图或公共页面源码变更，也不扩265服务许可。

全部新增构建/检查产物仅写`var/t1069-assets`和`var/t1069-checks`；主库.venv只作解释器，原客户端只读。没有读取凭据/本地配置，没有HTTP/SSH、进程管理、实服操作或主web缓存/manifest修改。正常页面按真实742实体和格点加载由root负责，本子任务不宣称已完成该正常页验收。

## 原源、帧与时间线

唯一原客户端根：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端`。

|原文件|字节数|SHA256|
|---|---:|---|
|MixMaster.exe|1306624|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|data/script/N0265.sct|26|6ea91327c879a2f4db6cd4bbf9a04732f1098e355b20f4ac2d7e68a27df0a2df|
|data/sprite/np012.ina|1754|333cb703bca18964e80cb1f893f34c90b80d2937760a28bcc3625ac4818ab9fa|
|data/sprite/np012.an|35910|f50e73f20d458b1079829bafee94b498b6cbd18d3a127fe23461efea616fbdbd|

SCT唯一行`265\t阿弗莱德\t12\t5\t0\t51\t0`。INA仅action0/direction0、单layer0、bank0/stride6；每步events全−1、flags32、rotation0、aux全0，无镜像/额外层。完整17步序列`[0,0,1,1,1,2,2,2,3,3,3,4,4,4,5,5,5]`，原步偏移496..1680间隔74。

AN六帧(x,y,w,h)为(-15,-90,33,99)、(-15,-90,33,99)、(-15,-89,33,98)、(-15,-89,33,98)、(-15,-89,33,98)、(-15,-90,33,99)，不透明像素数2320/2301/2285/2283/2285/2300。完整INA、元数据、原大小/SHA与逐帧像素SHA见`source-inspection.json`。

生成208×99透明RGBA图集，15231B，SHA256 `f0bb0e3eaad9d4d3f0d9f62feec4c830d5cb41332b911d0b4a47444559c674e3`。每帧每像素与独立`research_core_icons.pixels`解码逐字比对；透明/不透明数、原bounds、dx=x/dy=y−7、anchor=(−x,7−y)均核同；六帧已目视。17×50ms后回首帧停3000ms，总3850ms；独立25ms counter/deadline模型验证三周期及边界。Windows显示模式/初相与墙钟补步仍未验。

## 有限验证与回归

39项全部通过、零失败/错误/跳过：新265七项、旧29七项、旧300六项、通用NPC十项、纯mapping九项。覆盖源大小/SHA、原序列与像素/锚点/透明/时序、各源缺失/漂移、越界帧发布前拒绝、独立manifest、29/265同时生成时namespace互不混淆。未机械重跑全套。

保存的旧builder SHA256 `0132bd9b1a6556511c3478eff82071a6341bfd2f7aa477788d567f732e7a840d`。旧builder默认完整40与新builder显式旧40选择的43个输出（40PNG、JSON、JS、validation）既核size/SHA又直接比较bytes，全部相同。新默认全41中，旧40PNG及移除265后的旧actor JSON序列化逐字相同。全41完整catalog/validation正常新增265，不称其整体未变。构建后全部manifest源SHA再次核同。

旧测试方法不改，仅由验证脚本重定向ROOT至本次checks，TemporaryDirectory保留全部结果；包括旧29测试，绝不重新写T1065目录。详见`var/t1069-checks/run001/verify.log`、`result.json`、`regression.json`。`git diff --check`通过。

复现（在本独占树，不读取本地配置）：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t1069-checks/verify.py
```

每次新建runNNN目录，使用保存基线重建旧40/新旧选择40/全41，执行39项并复核T1065保全。单265构建：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir var/t1069-assets/test265 --resource 265
```

## 保全与交付

T1065原239文件清单在改动前全部逐项核同，清单文件SHA始终为`c7a4fb8844b347099dc40ef2b951b0443b98661e121b447b0cc3635c6ad9a83e`，不覆盖旧清单。原五份交付源码先逐字保存于`var/t1069-checks/t1065-delivery-source`，因此本次重叠源码增量不丢失旧交付版本。验证后原T1065全部var产物仍按旧清单逐项SHA相同，五份原源码快照也按旧清单复核；见`run001/t1065-preservation.json`。原源提交73e3eae2及其分支历史保留。

新产物：`var/t1069-assets/run001/baseline40`、`current40`、`current41`（root待审全41包）及`test265`。checks中保留原源报告、真实身份摘录、旧源码快照、基线builder/选择、复现verify.py、所有运行日志/产物和新独立inventory；inventory.py覆盖本次两var目录全部文件及五份交付源码，不自引用清单，清单SHA由最终交付记录。

一次只读报告结构探测误将views列表当mapping，抛AttributeError，未修改文件；随后直接遍历steps找到两处真实实体。该原失败与检查路径说明保留inspection-notes及工具记录。本次资源/测试运行没有失败；既有T1065原失败材料原样保留。

工作树、分支、旧/新全部独有产物保留，待root核审、顺序集成和归档，不清理。本任务只验静态普通资源链；实际正常页显示和业务服务不能由此冒称完成。
