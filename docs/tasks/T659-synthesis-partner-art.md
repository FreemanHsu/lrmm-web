# T659 · 合成伙伴原版动作资源默认接入

状态：限定离线交付已提交，等待 root 验收；无实服、地图可玩或视觉验收结论。
基线 `2c9e2ab`；工作树 `/Users/jun/.codex/worktrees/t659/lrmm-web`，分支 `codex/t659-synthesis-partner-art`。

## 改动与证据

默认构建由原23种扩为32种，新增 `SYNTHESIS_PARTNER_ACTORS=(21,29,77,101,195,213,249,258,272)`。选择来源固定为 T655 原有向合成配置，并在构建报告的 `synthesis_partner_selection_sources` 中逐种记录；这只说明原配置关联，不代表实时刷出、获取或视觉验收。

复用 root 已完成的 `var/t657-partner-assets/gameplay-assets-validation.json`，其文件摘要、九种原 sprite 对应、SCT/INA/AN 哈希和覆盖/输出摘要保存在 [小证据](../evidence/t659-synthesis-partner-art.json)。九种均为8方向、48 clips，缺动作/缺帧引用/空源帧为零。构建前复用现有严格映射与文件哈希守护；源改变拒绝发布，不重研 SCT/INA。

旧 T604 19种与 T614 23种完整历史构建哈希保持独立验证；默认集合的新增选择由扩展断言检查。新增一个有限一致性测试绑定 T655伙伴集合、已有导出与选源来源，并覆盖一个代表性源漂移拒绝。已有全像素/锚点/镜像/动作引用测试自然覆盖扩展32种，不复制同构测试矩阵。

## 专项验证

下列命令通过：13 tests / 31.332s / exit0。日志及源码指纹见小证据。只读使用主库配置定位原资源及既有地图（root明确授权），没有打印配置或覆盖共享cache。全部新生成输出在本工作树 `var`。

```sh
LRMM_CONFIG=/Users/jun/Repos/lrmm-web/config.local.json \
LRMM_ROUTE_EXPORT_ROOT=/Users/jun/Repos/lrmm-web/web \
LRMM_ASSET_TEST_TMP="$PWD/var/t659-assets/tests" \
PYTHONPATH=tests/assets:tools:gateway PYTHONDONTWRITEBYTECODE=1 \
/Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest \
  test_beginner_actor_assets test_quest2_route_assets test_map023_actor_assets -v
```

保留原图像素/镜像/锚点/动作引用、原输出哈希和源变更发布前拒绝断言。未运行整默认检查；无公共网页、网关、manifest改动，无SQL/HTTP/Chrome/会话/进程操作。实际默认共享构建、manifest、自然核心获取与后续游戏验证由root负责；原INA默认时间和既有动作0..5范围不扩大为完整原版战斗效果/攻速真实性。

## 停工及清理交接

唯一需归档的未跟踪运行产物为 `var/t659-assets/tests.log`，摘要已入小证据；临时测试导出自动清理，可用上述命令重建。新增提交文件仅builder、原3个assets测试、本任务与小证据。任务停工后由root先验收/集成并确认补丁等价，再按里程碑规则归档该日志并清理任务树及临时分支；本任务不执行删除。

## root集成验收
74d3a31→162265a；root默认重建32种，9种PNG和覆盖与原独立导出一致；assets-manifest全部133文件bytes/SHA核对，变更2共享索引/报告及9PNG条目。root13资源专项30.221s exit0，原像素/镜像/锚点及历史19/23构建哈希保留；见evidence/t659-root-cache-01.json。未重复整默认（此次仅资源builder变化，默认643aadc已通过）。新32种实际地图显示与Windows对照仍待。
