# T410 专用第三角色正常创建与首次入图驱动

状态：仅离线准备，未操作实服。基于 fc7db706205a01dcf3c041a6c5b9885190e4b874，仅新增本任务三个文件。用户已授权测试虚拟资产与正常客户端创建；root负责集成、fresh运行前核验和唯一实服执行者租约。

## 正常可玩流程

固定 slot2 / 1707120702 / type0 / head8569。正常选角登录后，必须从当前同一Manager完整02看到且只看到slot0 arlen1707 lv200和slot1 1707120701 lv1，完整保存两行公开数据。slot2已占、重复槽、遗漏行、旧行变化、任何旧未知创建均停止，不删除/重置/覆盖。

当前03仍须严格为四类各4/4/4/4加5点，总计21；按正常DOM依次点击力量、敏捷、准确、幸运、力量，共五次，最终6/5/5/5，余点0。root已澄清此前“一点力量”为简写错误。请求UUID由正常UI产生并校验v4，禁止复用当前历史journal身份。

唯一成功POST序列：`login → characters/templates → characters/create → characters/select → logout`，每个最多一次。创建后必须原epoch、同Manager计数、05结果created_unverified+listed、完整新02恰好三个角色、旧两行逐字段不变、selection_id推进、journal匹配，才允许选择slot2。HTTP409可能仅旧selection换代；必须由权威新列表/结果证实后才能继续。未知/超时不重试、不第二次登录、不直接发05/06。

首入要求真实130/ready和完整背包、装备、宠物、技能、任务屏障。保存实际player/free_points/14项属性HPMP/skills/skill_points/inventory/pets/quests，不照抄历史坐标、自由点或初始资产。正常角色面板显示和截图，以及限定可见实体公开kind/id/resource/level/cell/status/hp/max_hp（有才记录，不补值、不带他人名称）供下一闭环复用。不移动、战斗、领取奖励或BB分配。

## 保护与证据

复用T186只读journal/模板/result验证和T392有界HTTP、浏览器响应body比对SHA、源码/提交/loaded gateway证明。T186的slot1 SQL、单旧角色假设和journal必须缺失条件均不复用。已知已完成journal可读，先归档其公开记录和SHA，再由正式服务器更新；driver不写、清理或归一化journal。任何未知记录均停止。

正常退出失败不重复退出。异常时仅核同epoch/retry0的自有连接，两次确认context不变后单次cancel（仍在waiting）或logout。已换代则不碰新连接，报告root_action_required；未知结果保留journal。桥token只临时内存，不记录header、config响应、原始wire或凭据。报告保留失败，不重写为成功。

总执行240秒/900次边界检查，单次等待25秒、HTTP读取5秒；自有清理另给35秒/8次。root PID/cwd/loaded来源为独立attestation，不声称本工具完成进程检查。需要已生成创建预览/名称策略/地图缓存；隔离工作树缺少缓存属预期，未在此运行浏览器或创建缓存。

## 离线验证与root执行

离线命令（`PYTHONDONTWRITEBYTECODE=1`避免cache写入）：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_growth_hero_creation_driver.py -v
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/check_growth_hero_creation.py --help
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/check_growth_hero_creation.py --print-source-digest
```

root集成后先fresh核独占租约、offline/close、PID/cwd/loaded及完整源commit，重新计算digest。历史T407 offline58/close57、PID89801/loaded04ecb1d只作背景，不能直接当当前证明。首次实际运行示意（尖括号全部替换为fresh证据）：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_growth_hero_creation.py \
  --exclusive-root-lease \
  --source-commit <FULL_INTEGRATED_COMMIT> --source-digest <CURRENT_DIGEST> \
  --loaded-gateway-commit <FULL_LOADED_COMMIT> \
  --gateway-owner-pid <CURRENT_PID> --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch <CURRENT_OFFLINE> --expected-close-epoch <CURRENT_CLOSE> \
  --expected-zone-connections <PREVIOUS_CLOSE_ZONE_COUNT> \
  --output var/t410-growth-hero-creation-01
```

失败后不通过修改输出编号自动重跑创建。root先确认原结果；本工具不能证明SQL耐久或后续重登恢复，不把已listed或首入写成持久化验收。

离线结果：上述6项 unittest 全部通过（0.005秒）；`--help`、`--print-source-digest`及`git diff --check`通过。仅工具边界证据，不代表真实创建、首入或保存验收。集成后digest必须重新计算，不复用本工作树指纹。

## 里程碑交接与清理

本任务交付后停写，root审核并集成。里程碑验收时由root核停止使用、补丁等价/实际集成、无独有成果；先归档必要var证据再清理任务worktree/临时分支。此隔离任务未产生实服var证据、未做清理或推送。
