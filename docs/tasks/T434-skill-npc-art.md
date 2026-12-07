# T434 · 正常技能入口 NPC267 原图集

2026-12-07；隔离分支 `codex/t434-skill-npc-art`，基线 `809ddd4ea149460910899278d00601af7fb3237c`。只改 builder、本任务新增 asset test 和本文；只向自己工作树 `var/t434-npc-art` 输出。原文件只读；无网络、18800、账号、SQL、进程操作、真实 journal 或配置读取。主缓存、地图实服与最终验收归 root。

## 结果与原件

T418 已确认的 `N0267.sct` 原字段完整复验为 `267 光荣石碑 56 5 0 51 0`。复用已验客户端 `np%03d.ina` NPC 派发与现有 EXE 指纹检查，sprite56 对应 `np056.ina`，唯一开启层名 `np056` 对应 `np056.an`；不是按 resource267 猜同号素材。没有新增服务策略或技能规则。

原根目录 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`：

|文件|字节|SHA256|
|---|---:|---|
|data/script/N0267.sct|26|`43c629e68d6f2be3e3d598a20d9a1a9528410f74d5c5bdfb3d02eb3924936bf5`|
|data/sprite/np056.ina|570|`89dd0c311c40509852d2df5de1a8881d6ff1c08c2f166d1193c6af33999929b8`|
|data/sprite/np056.an|20196|`501e23d6b91d9bc4b99c8157132055ba3bafbd5b5ab0523d0a11d239335056cb`|

INA完整解析消费570字节：action0（offset484），方向1，direction offset0；仅一逻辑步（offset496），events全-1；仅layer0开启、order0/frame0/rotation0/flags32/aux全0，其余层frame-1且关闭；stride1、banks0，无镜像、额外图层或事件。完全落在现有能力内，未改解码器、合成器或通用加载器。

普通AN只有一帧，边界 `(x,y,w,h)=(-59,-120,119,146)`；独立 scanline decoder 得到8989不透明源像素，序列JSON SHA `cfddb351c5a9ec1e479cb92649c232789793d8dbc7b98c42fa4e5843cc5d2be1`。输出119×146，原绘制y−7只应用一次，`dx=-59,dy=-127,anchor=[59,127]`。已查看原色静态石碑图集，透明周边保留。

SCT第四字段5复用已证NPC逻辑：单步50ms后step0暂停3000ms，周期3050ms；所有时间都显示同一静态帧。保持 `phase_verified=false`。不重新研究原计时链，不宣称Windows墙钟行为。

## 实现与定向验证

`VERIFIED[267]` 加入三份指纹、sprite56、menu_type51；默认构建 `[16,17,28,267,383]`，可单独 `--resource 267`。catalog schema/profile未改。limitations首句改为“仅显式指纹核验的NPC美术”，避免随着注册表扩充产生过期名单；旧actor仅该说明文字改变，渲染数据和PNG不变。

实际运行：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_skill_npc_assets.py -v
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t434-npc-art/catalog
```

5 tests PASS（0.634秒），零跳过：完整SCT/INA字段与引用；独立decoder逐一比较全部RGBA像素、透明度、bounds/anchor；namespace与JSON/JS一致、静态周期；既有4NPC的全部actor数据（仅排除scope说明）与修改前冻结hash一致、4PNG字节hash一致；三份新原件分别缺失/损坏时全选构建不发布任何产物。`git diff --check`通过。不运行重复全仓回归或需要其他var目录的历史suite。

**root集成配套**：既有 `tests/unit/test_npc_asset_mapping.py::test_namespaced_identity_and_reviewed_scope` 和 `tests/assets/test_npc_assets.py::test_catalog_namespace_and_manifest_hashes` 都硬编码四项集合，需加入267；这两公共文件不在本任务写入范围，已即时告知root。T267旧离线harness仅覆盖原4NPC；本任务不将其扩为新石碑实测。

## 产物归档与清理

完整输出目录 `/Users/jun/.codex/worktrees/t434/lrmm-web/var/t434-npc-art/`，`baseline/` 是修改前4NPC构建，`catalog/` 是5NPC构建。`archive-manifest.json` 枚举这两目录全部文件的字节数/SHA及实际验证摘要；它的 SHA 为 `3fdb30e78260d9318d0547842e5f9a988b66f0af38566065cef43023438ddd80`。root清理任务工作树前先归档整个目录及该清单，不能仅删工作树后依赖临时var。源资源不入库；上述命令与固定源hash可复建。

|产物（相对于输出目录）|SHA256|
|---|---|
|catalog/npc/267.png|`4165eac1d7727d638959a3832ff3c7670cc22a2d257576a72b9201467a227e6e`|
|catalog/npc-assets.json|`1d4ec0e3a6db94a91317e5e3883f6b151d5425ccc0ff34971a87259e738f2a96`|
|catalog/npc-assets.js|`5ed81eca7ecc5b90c23994f01e70ede02963b3281b6c02e02ea80d9e54fb13ab`|
|catalog/npc-assets-validation.json|`a95b85ea5892d66eed10126893c36c171337f8fb55ed8e3ae8a7da5f5f17c83d`|

未验：当前服务器可见实体、地图摆放、正常菜单学习、恢复与保存、浏览器实际267渲染、Windows活动显示模式/视觉比较。静态图集支持不等于这些功能已验收。交付后停写，root统一接入/验收/里程碑清理。
