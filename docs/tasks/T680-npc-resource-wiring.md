# T680 · 057 实际 NPC18/19 的资源接入

2026-12-08；基线905eb48fac0c85d0547b6a3921d2956f8d778976，任务树`/Users/jun/.codex/worktrees/t680/lrmm-web`、分支`codex/t680-npc-art-wiring`。有限离线交付；root独占后续共享缓存更新、正常浏览器/实际恢复验收。无API、SQL、游戏操作、网络、服务进程、凭据或共享缓存写入。

## 精确原因与最小修复

T676 actual01入图314的`steps[3].state.world.entities`表明：`5:18`为resource201、cell[130,95]；`5:19`为resource207、cell[128,86]。截图标签里的18/19是实体槽号，不能用作SCT资源号。T674注册的是原N0018/N0019合成助手，资源本身正确，但不能覆盖这两名实际实体。

实际报告SHA为`2b5bd275a7b3805134b518f871c488c3e96d354d8c7ad8aa8c21a0a0fc27fc6d`；实际加载`npc-assets.js` SHA为`5b2e66d5df285d5f224b589252f4dcd3e1cbcdbb9b37d46109d1efa802911ac6`，与root只读缓存一致，含全部13旧NPC以及npc:18/19。`build_gameplay_assets.py`只写独立GAMEPLAY_ASSETS，GameplayUI已正确合并NPC_ASSETS并用kind5/resource查找；没有覆盖或merge故障。

生产只在`tools/build_npc_assets.py`的VERIFIED新增201/207及六个原文件指纹：201为凯利克/np045，207为狄默亚/np001，均是已有严格type51零正文布局。不把18/19建立成别名，不改解析、绘制、服务权限或经济规则。七个既有测试的目录全集只增加两资源，原输出/像素断言不变。旧13完整actor规范JSON和PNG SHA全部保持；独立33个gameplay actor缓存与builder均未动。

原文件SHA、实际实体、旧13摘要及独立gameplay缓存摘要见`docs/evidence/t680-npc-resource-wiring.json`。

## 原资源与验证

201 INA为8方向、单layer0、stride21/banks5，action0有26步、action1有2步，54独立texture；原action0的direction_offsets=[0,7,0,5,4,3,2,1]，按已有原规则解析后bank=[0,0,2,0,0,0,0,0]，action1采用5bank反射。207 INA为1方向、单layer0、action0有24步、6帧。所有步骤flags32、rotation0、aux0、事件-1。复用已有25ms/threshold2及loop pause3000ms；201 action0周期4300ms/action1为3100ms，207为4200ms。未重做Windows调度/首次相位研究。

查看了两个透明PNG图集：201正常direction0为深色尖帽披风人物，207为棕发持棍人物。201原AN同时含0x7530缺帧及彩色块帧，完整导出保留原内容，不隐藏或替换。新增像素检查覆盖所有实际引用的非空帧、镜像、透明度和y-7锚点；缺帧必须精确透明1×1及原空bounds。

新增`tests/assets/test_map057_actual_npc_assets.py`5项通过，0.957s：实际报告指纹与实体/资源区别、原SCT名称及来源、完整INA输入/引用/镜像/像素/锚点、13旧actor/PNG不变、真实实体+生成JS经过现有drawEntity路径的atlas/标签/无placeholder核对，以及缺失/篡改原源拒绝且零部分发布。canvas及图片ready为明确mock，不作为浏览器或实服证明。

已有unit映射8项0.027s、T674资产8项0.423s、T638资产5项0.402s及四个受影响旧目录断言0.009s通过，共30项、零跳过。后四项直接注入本次完整输出，避免旧setUpClass写其他任务var；可复现脚本与完整结果归档。未重跑全默认回归或无关游戏业务测试。`git diff --check`通过。

新专项首次因测试误把direction_offsets当绝对bank而1失败，修为原既有规则的明确bank表；第二次因测试遗漏原AN缺帧而1错误，补透明1×1断言。两个初始失败摘要原样保留，均未改生产算法；最终五项通过不覆盖前两次记录。

## 私有产物与交付后检查

`var/t680-assets/`含修改前13NPC baseline及摘要、完整15NPC输出（15PNG+JSON/JS/validation共18文件）、两次初始失败摘要、最终五项结果、既有25项完整日志/复现脚本及交付manifest。解释器`/Users/jun/Repos/lrmm-web/.venv/bin/python`，原根`/Users/jun/Documents/lrmm/client-test/猎人mm客户端`只读，`PYTHONDONTWRITEBYTECODE=1`、`LRMM_CONFIG=/dev/null/t680`、`LRMM_ASSET_TEST_TMP=$PWD/var/t680-assets`。构建：

```
python tools/build_npc_assets.py --client-root "$CLIENT_ROOT" --output-dir var/t680-assets/output
python -m unittest discover -s tests/assets -p test_map057_actual_npc_assets.py -v
python var/t680-assets/run_regression.py
```

root集成后重建完整15NPC缓存并核manifest；在T679正常恢复闭环内确认实际201/207的画面与资源加载即可，不重复T676召唤/移动。此任务不授权打开NPC服务或扩大其它未支持NPC；201/207真实显示及恢复前后画面尚待root验收。

里程碑验收后root先归档全部必要var文件并核manifest、Git提交/补丁等价及无活跃任务使用，再清理本工作树与临时本地分支。任务交付后停止，不自行删除/推送或改main。

root集成a38cc26→ed34f5a，私有40文件已逐SHA归档，完整15NPC的18输出与私有输出完全一致；138缓存manifest逐bytes/SHA通过。43NPC资源测试4.234s、8映射测试0.024s通过。第一次43项检查唯一Npc251目录全集失败，原因是测试读取尚未重建的旧13NPC缓存，完成root独占重建后原断言原样通过；旧失败日志保留。实际画面待T679，不提前标实服验收。
