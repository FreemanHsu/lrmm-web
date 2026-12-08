# T809 NPC77 原始素材

状态：原始素材注册与离线验收通过；当次目录、网页集成、地图显示与商店营业证据由主线另行验收。

## 交付

- `tools/build_npc_assets.py` 增加 NPC77 的 VERIFIED 指纹和精确布局 `(2, 1, [7, 7], [], 1)`，复用普通 np044 解析和绘制。
- N0077.sct：`b278fbe9e48aaae91beb0a9e08d111b625c3758b98f9ffd151b15df72075fe90`；原行 `77 / 预备商人 / 44 / 5 / 0 / 2 / 1`。
- 原正文保留“嗨！还没开门的商店，推门是不礼貌的~！下次再来吧！”，菜单保留“买@卖”。素材构建器没有增加营业或购买授权。
- np044 已有 NPC90 注册与 T555 独立逐帧像素证据；本次复用，不重新研究 Windows 或服务规则。
- `tests/assets/test_npc77_assets.py` 覆盖原始指纹、正文/菜单布局、错误布局拒绝、8 帧 RGBA 与既有证据对应、每步源引用与 NPC90 一致、发布数据仅含既有素材字段。

## 结果与产物

基线主库 `10b7e4e`；改动前 builder 已在 `var/t809-assets/before/` 生成 31 个 NPC，改动后 `var/t809-assets/after/` 生成 32 个。`var/t809-assets/comparison.json` 对所有旧 actor 的规范 JSON 与所有旧 PNG 逐项核对：31/31 完全一致，输入和输出 SHA256 均已保存。

NPC77 共 8 张纹理、单方向、23 个 INA 步；采用既有理想 tick 模型，总周期 4150ms（含 3000ms 暂停）。NPC77 PNG 与 NPC90 PNG 字节相同，SHA256 为 `da030f58f49aaae4f9763c507a0942de26a1f3e43760be7319fa0544da9ad10f`。

独立构建只写入 `var/t809-assets/`；未发布到共享 `web/` 或 cache。未进行游戏、SQL、HTTP、Chrome、进程配置或原客户端目录写入。无 Git 提交。

主 agent 整合后须归档 `before/`、`after/`、`comparison.json`、`record_comparison.py`、`test-npc77.log`；必要证据不要只留在可能被清理的 var 目录。

## 复现

```sh
.venv/bin/python -B tools/build_npc_assets.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir var/t809-assets/after
.venv/bin/python -B var/t809-assets/record_comparison.py
.venv/bin/python -B -m unittest discover -s tests/assets -p test_npc77_assets.py -v
```

测试结果：3/3 通过，日志 `var/t809-assets/test-npc77.log`。比较脚本使用已保存的改动前产物；若需重新生成 before，可从基线 `10b7e4e` 取原 builder 在隔离位置运行，或用当前 builder 显式选择 `VERIFIED` 中除 77 外的资源（后者只重建旧资源，不替代本次真实改动前后比较证据）。

## 待验与整合提示

- 不把原正文改为“营业”；实际 9C、当次服务状态、商店 API/政策均由主线核对。
- 真实地图可见、玩家点击与名字/菜单显示须在主线发布后验收；本任务仅完成静态原始素材。
- Windows 显示模式、真实时间相位未验，不重复开启该研究。
- 默认注册表新增 77 后，既有硬编码全集断言需要主 agent 更新。涉及 `tests/unit/test_npc_asset_mapping.py` 和 `tests/assets/` 中 `test_npc_assets.py`、`test_service_npc_assets.py`、`test_skill_npc_assets.py`、`test_synthesis_npc_assets.py`、`test_npc251_assets.py`、`test_map023_npc_assets.py`、`test_map057_actual_npc_assets.py`、`test_map057_view_npc_assets.py`、`test_map111_view_npc_assets.py`。这些文件超出本子任务归属，未修改；未声称整个既有资产套件已通过。

root接线：完整32 NPC已发布，195缓存文件逐个核hash，旧31 actors/PNG与原主缓存完全相同。root16原资源项通过；首轮完整输出清单增加77导致历史精确hash失败，第二轮移除77后np044来源键插入顺序仍不同；第三轮仅恢复原31资源键顺序后完整历史34文件hash全等，失败日志保留var/t809-root-assets[-02].log，最终-03.log。未改历史证据和旧像素。比较工具持久化tools/record_npc77_evidence.py。
