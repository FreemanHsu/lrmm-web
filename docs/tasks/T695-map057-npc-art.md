# T695 · 057 当前视野 NPC 原图补齐

2026-12-08；基线7034acb，独立树`/Users/jun/.codex/worktrees/t695/lrmm-web`、分支`codex/t695-map057-npc-art`。只读原资源与已归档实服报告，离线构建；无游戏/API/SQL/网络/Chrome/服务进程操作，无凭据或root共享缓存写入。root负责集成与后续缓存/实服验收。

## 有限范围与交付

从T691 actual03的325/326全部`steps[].state.world.entities`，按kind5/resource去重得20项；报告SHA为`ba75545f51a8ed91b2b609f2136132e13a4301949fd4da64d723d903a3138d98`。阅读`entry-minimap.png`、`merchant-minimap.png`确认其临时标记，未把实体槽号当SCT号。当前root已有15NPC缓存，当前视野其中4项已有原图；本次新增14项，完整构建为29NPC；2项因不同源像素机制保留欠项。

| 实体 | resource | 原名 | SCT→sprite | 结果 |
|---|---:|---|---|---|
| 5:2 | 9 | 宠物用品商人 | N0009→np004 | 新增原图 |
| 5:3 | 10 | 特殊武器商人 | N0010→np001 | 新增原图 |
| 5:6 | 28 | 恢复宠物 | N0028→np003 | 复用已验原图 |
| 5:7 | 32 | 服装商人 | N0032→np006 | 新增原图 |
| 5:8 | 33 | 武器装备商人 | N0033→np009 | 新增原图 |
| 5:11 | 57 | 特殊道具商人 | N0057→np002 | 新增原图 |
| 5:12 | 70 | 兵斌 | N0070→np027 | 新增原图 |
| 5:14 | 80 | BOSS套装商人 | N0080→np026 | 新增原图 |
| 5:16 | 90 | 普通道具商人 | N0090→np044 | 复用已验原图 |
| 5:17 | 91 | 蛋蛋店 | N0091→np060 | 新增原图 |
| 5:18 | 201 | 凯利克 | N0201→np045 | 复用已验原图 |
| 5:19 | 207 | 狄默亚 | N0207→np001 | 复用已验原图 |
| 5:41 | 377 | 派吉 | N0377→np062 | 新增原图 |
| 5:43 | 742 | 宠物兑换C | N0742→np553 | 新增原图 |
| 5:53 | 978 | 坎布 | N0978→np084 | 新增原图 |
| 5:54 | 981 | 宠物兑换B | N0981→np553 | 新增原图 |
| 5:57 | 1152 | 称号更换 | N1152→np054 | 新增原图 |
| 5:59 | 1348 | 兽的力量 | N1348→np618 | marked AN待接，保留临时标记 |
| 5:60 | 1420 | 昆虫的力量 | N1420→np620 | marked AN待接，保留临时标记 |
| 5:61 | 1577 | 道具制造者 | N1577→np042 | 新增原图 |

生产改动仅`tools/build_npc_assets.py`：新增14项固定SCT/INA/AN指纹，扩充精确文本行布局。原type2/3限制保持；仅允许已审核type1/5/12资源的具体行数和padding，type1为正文无菜单。所有新增可用INA均为单方向、单层、action0、flags32、无事件/rotation/aux效果，复用既有绘制算法和y−7锚点。742/981原loop_delay_flag=0，循环600ms，无3000ms暂停；377 flag=3仍按已有非零暂停规则。没有改服务策略、经济操作、前端公共接线、原资源或怪物fallback。

1348/1420原SCT、INA与AN均存在，指纹及容器证据已保存。各AN含30个`0x7531` marked帧、无普通/marked混合、无尾部；原普通RGB555解析拒绝。其像素需要marked保留量/原混色路径，不能直接当普通PNG。两项未加VERIFIED，构建选择仍拒绝；现有renderer继续明确临时标记，不误用数字同号怪物资源。此处为具体独立机制欠项，不阻塞14项普通原图集成。

## 检查与证据边界

`docs/evidence/t695-map057-npc-art.json`包含20资源对应实体/坐标/出现步骤、原SCT头/行宽、源指纹和INA引用摘要、旧15 actor/PNG指纹、2未解决项及检查结果。`var/t695-assets/new-source-references.json`通过既有`research_npc_art.py`复验原EXE/反汇编指纹与14项完整源引用、原像素摘要；未重开已有绘制/调度研究。

新增8专项最终通过，1.950s：真实报告完整资源集合、原SCT/指纹/INA/时间、每新增texture独立原扫描线像素/透明度/锚点、旧15 actor与PNG逐SHA不变、严格文本布局拒绝、所有新增源缺失/篡改零部分发布、marked保留欠项、真实20实体经过生产drawEntity的18原图/2临时标记和不误用怪物同号。canvas和图片ready明确mock，不冒称浏览器或实服验收。

受影响全NPC资产51项首轮50通过、1项旧目录全集断言未列新增14项；补齐列表后该项单独通过（0.844s），原像素断言不变。51项中的新增8又在最终专项全部通过。映射unit8项通过，0.027s；`git diff --check`通过。未重复无关全经济/实服验证。

保留失败：`special-01.log`发现np618 marked机制，随后将1348/1420移出普通注册并记欠项；`special-02.log`中两个布局拒绝样例错误地只修改未padding正文内容，合法内容不该被形状解析拒绝，修测试为污染尾部padding；`npc-regression.log`保留旧目录全集唯一失败，`catalog-followup.log`为补正复验。最终通过不覆盖旧失败记录。

已查看14项首帧contact sheet：商人/兵斌/派吉/称号更换/道具制造者、蛋蛋店摊位、742/981原PC气球云、978飞行帽企鹅均来自原AN。91摊位比人形大，仍保留原尺寸；742/981同源但保留独立身份。原Windows显示模式、初相/停顿追赶以及本次新增图的真实网页视觉仍未验。

## 重建、归档与清理

解释器可用`/Users/jun/Repos/lrmm-web/.venv/bin/python`；先在当前独立工作树设置以下变量，全部输出只写本树var，不读取账号：

```sh
export PYTHONDONTWRITEBYTECODE=1
export LRMM_CONFIG=/dev/null/t695
export CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
export LRMM_CLIENT_ROOT="$CLIENT_ROOT"
export LRMM_ASSET_TEST_TMP="$PWD/var/t695-assets"
export LRMM_MAP017_EXPORT_ROOT="$PWD/var/t695-assets/output"
python tools/build_npc_assets.py --client-root "$CLIENT_ROOT" --output-dir "$LRMM_MAP017_EXPORT_ROOT"
python -m unittest discover -s tests/assets -p test_map057_view_npc_assets.py -v
python -m unittest discover -s tests/assets -p '*npc*assets.py' -v
python -m unittest discover -s tests/unit -p test_npc_asset_mapping.py -v
python tools/research_npc_art.py --client-root "$CLIENT_ROOT" \
  --client-asm '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt' \
  --resource 9 --resource 10 --resource 32 --resource 33 --resource 57 \
  --resource 70 --resource 80 --resource 91 --resource 377 --resource 742 \
  --resource 978 --resource 981 --resource 1152 --resource 1577 \
  > var/t695-assets/new-source-references.json
```

`var/t695-assets/delivery-manifest.json`逐文件列bytes/SHA，必须在清理前整体归档`var/t695-assets/`：包括15NPC baseline、29NPC output（29PNG+JSON/JS/validation共32文件）、原引用报告、首帧检视图、所有失败及通过日志。目录外其他测试临时目录为空，无独有成果。root集成后独占重建共享缓存与更新资产manifest，可逐SHA比对32输出；无需前端改线。真实新增图验收可并入后续正常玩法，不以新经济操作专门重验美术。

交付后停止写入；root确认停止、验收集成、补丁等价及必要var归档，再按里程碑规则清理任务树/临时分支。保留main/主集成/活跃任务，不自行删除、改main或推送。
