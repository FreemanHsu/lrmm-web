# T220 — 057/type4 固定只读部署探针

2026-12-07；root 分派基线 `436243b`，共享目录独占工具、单测和本报告，不运行 Git。已读 README、CURRENT、CONTRACTS、T219 报告、T211 工具与创建存档安全 helper。本轮仅本地实现和 mock；未读账号配置/安装秘密，未执行 HTTP、SSH、console、SQL、进程操作、真实游戏或缓存更新。T219 尚未提交工具未被导入或指纹依赖。

## 有限范围

`tools/check_pet_revive_deployment.py` 供 root 后续取得真实只读操作权、冻结源码并复核运行状态后执行，本报告不授予该权限。当前写死网关 PID42453、loaded `c4aaff5`，严格 standalone/offline5/retry0/connectedfalse/readyfalse，last_close epoch4/complete true/roles 精确 login、manager、zone。读取前后及最终状态必须完全一致，不接受自动推进 epoch 或恢复重试。

只有两个固定 console 操作，各自正常退出：

1. `sha256sum /proc/4894/exe /proc/4895/exe /root/mm2/server/zs1/ZoneServer`。PID 和参考映像来自 T211 公开报告；三条 SHA 均须 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。不搜进程、不读配置/脚本、不找替代 PID。若 PID 已变，应停止并由 root 独立核实，再另审工具。
2. 精确 SQL：

```sql
SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE birth_zone_idx=57 AND type=4 ORDER BY idx;
```

不加额外 schema/count/账号/资产查询。SQL 无 LIMIT，以保持分派的精确语句；传输累计上限65536B、每阶段时间边界、单console 50秒、全任务180秒。工具仅接受0..64条完整5列数字行，idx唯一/u16（root后续纠正排序假设，见下）、type4、zone57、坐标u8；64为工具安全上限，不是预设NPC数量。NULL、负数、漏列、多列、杂项警告、重复、乱序、越界均拒绝。零行是零行观察，不暗示某个资源或存在两个实体。

## 安全边界

复用已有 `load_credentials` 在内存提取凭据，复用 T190 的固定本机 GET/no-redirect/no-proxy、输出路径/离线门禁/总deadline helper。T220 独立有界 console 适配器只接受 images/configuration 两个内部枚举，不接受 SQL、路径或命令参数。凭据只走 SSH stdin/内存与 bash `read -s`，不放 argv、日志、报告；数据库凭据使用单条mysql命令环境变量，完成后清 shell 密码变量。未改公共 helper。

console 结果先解析固定开始/结束哨兵，逐行验证，不沿旧 helper 静默丢弃未知行。只有确认 shell prompt 后才允许发 exit；命令异常时先有限读取 shell prompt，确认后正常 exit，再等 login prompt。未知登录/密码/执行阶段不会盲发 exit。无法确认 logout 时失败、无配置结论、不重试；调用方报告 console_logged_out=false，root 后续处理。网络断开、SSH硬超时/总deadline等情形无法保证正常退出，报告不会将其当成功。

两次console各自 logout=true、映像和SQL严格验证、前后6次offline采样及14次源码检查全通过，才一次发布 `images`、`npcs`、`observed_row_count`。失败不带部分结果、原console、异常正文、秘密路径或凭据；仅静态失败码和白名单阶段。源指纹覆盖本工具、直接及传递安全helper、测试/报告及两份公开历史证据。它说明磁盘字节，不能证明网关实际加载版本；PID/loaded commit/exclusive lease仍是root声明，不是进程探测或已获取锁。

CLI 严拒缺失 opt-in、重复选项、缩写、混合digest模式、错误PID/loaded版本、错digest、任意query。输出仅新建非符号链接 `var/*.json`，不覆盖历史。digest模式仅读取固定源码/公开证据，不读取安装文档或联网。真实执行示例仅供 root 审查，不在本任务运行：

```sh
python3 -B tools/check_pet_revive_deployment.py --print-source-digest
python3 -B tools/check_pet_revive_deployment.py \
  --exclusive-root-lease --read-only --gateway-pid 42453 \
  --loaded-source-commit c4aaff5 --source-commit <冻结的工具提交> \
  --source-digest <重新计算且已审核的摘要> \
  --setup-doc <既有安装文档绝对路径> --output var/t220-pet-revive-deployment-01.json
```

## 不作出的结论

固定两PID映像相同不证明当前map57路由、运行Lua VM、内存NPC配置或某次服务调用。SQL idx/出生格不证明当次kind5网络索引、客户端Nxxxx映射或可达性。报告明确保留 `loaded_npc_configuration_verified=false`、`client_resource_mapping_verified=false`、`service_enabled=false`、`tax_observed=false`。不猜资源1、两个NPC、默认tax100、费用、余额、付款权、复活或召唤许可。后续源映射/被动实体/9B9C/费用和消费授权仍由root单独安排。

## 离线验证

运行 `python3 -B -m unittest discover -s tests/unit -p test_pet_revive_deployment.py -v`：30 tests PASS。测试将 HTTP、凭据加载、console/SSH/socket 全部 mock；适配器协议用内存 FakeSocket覆盖真实函数。覆盖六次offline采样、14处源码门禁、空/64/超限行、类型/范围/排序/重复、固定三映像、未知prompt不发exit、异常后确认shell再退出、logout未确认、传输上界、脱敏、CLI全部授权门禁与输出路径。另仅执行 `--print-source-digest` 离线摘要模式，摘要在交付消息提供；没有真实探针执行。

状态：本地实现待root独立验收；无实际057/type4配置、税或实服交易证据。

## Root 首轮实际失败与最小诊断补丁
04e64d8/摘要99250a…1150实际01两console完成并退出、五次offline5/close4采样一致，失败发生在配置本地校验或最后source guard前；8源当前指纹均一致。原报告未保留配置行，因此不能推测字段或放宽限制。root仅新增固定失败枚举、字段名和单个u32范围数字诊断（无原行/异常文本），并将source_guard/配置校验阶段独立记录。该数字仅固定公开NPC配置失败值，绝非已验配置；全部原门禁保留，下一次执行另冻结并登记。失败原报告保留evidence/t220-pet-revive-deployment-01.json。

第二轮4cfd1e0明确失败为configuration_validation/idx_order_or_duplicate，第三行idx16，两console已正常退出；无凭据/原行外泄。先前schema只核列名，没有核idx SQL类型/排序规则，强制数字递增缺乏依据。root改为保留相同固定ORDER BY查询、逐项u16范围及唯一性校验，最后本地按数字canonical sort；不放宽重复/字段/坐标/数量等限制。新增词法式顺序1,118,16与反序测试、原数据不变和跨序重复拒绝；此为工具假设修正，不更改游戏或数据库，也不声称真实SQL类型已知。失败02仍原样保留。
