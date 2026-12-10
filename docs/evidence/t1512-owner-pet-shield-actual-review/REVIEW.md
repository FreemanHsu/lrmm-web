# T1512 独立实际有限验收

结论：有限接受实际 888 的唯一主人技能 7 / Lv5 对活动槽 0、resource 543 请求及正常退出。独立状态为 `independent_owner7_pet_first_cast_verified`。没有执行任何网络、SQL、游戏或浏览器操作，也未导入根执行/审计入口；原实际报告未改。

## 实际原包与资产

- 原 75 条捕获 RX 按真实 epoch/时标重放：完整 66、8×67、68、43、44、两份 46、4A；唯一相邻主人 BD MP 915→865 与技能 7 的 99(result=1)，不是宠物 MP，也不等待或捏造 45 效果证据。随后真实 BD 865→887 已单独记录。
- 根实际 dispatch 前像和 flow 前像分别重建完整双证，与各自原 receipt 精确核同；没有用根审计结论替代原包证明。唯一 4 POST 为 login/select/cast/logout；取消和同 entry 硬刷新零 POST，无第二施放、移动、经济或恢复请求。
- 实际 885 最后完整前像及三条尾包，按原时间窗口桥接到 888；完整八宠、九个既有 timer、库存、装备、主人/技能/SP/GP/44 等沿现真实 reducer 重证。10 个实际完整快照（含根派发前像）逐时标重放，结果再与根记录比较；最后完整快照之后捕获尾包为零。
- 这次三只活动宠跨 entry HP/MP 差值均为零，但不能据此关闭全局活动宠回退欠项。原 880→882 主人 MP 877→899 的 +22 仍原因未明；本次有 BD 的 +22 不解释那次无证据的 +22。

## 认证、来源和退出

- 从归档源码仅提取纯 `auth_boundary` AST，以本次已过滤安全认证事件、真实 roster 和请求重算，核唯一初始认证 888。未读取原始认证秘密或重新访问服务。
- 正常终态 offline 889，last_close 为 epoch 888 的 login/manager/zone 全部 complete；与独立 offline-after 一致。历史 active lease、runtime、pins、部署 stop-before/after/startup 链及 released lease 均核绑定。实际窗口 15.770051 秒，未重放业务。
- execution tar 的 603 个普通成员逐字节 SHA 与原 source map 核同；其中 564 个 tracked 成员与执行提交 `7b81d87c2a546eb69eebd0ef7969e873d4a8aa34` 相同，39 个非 tracked 成员由原 tar/source map 固定。
- **来源覆盖限制：发现至少 7 个传递导入 tools 模块不在原 603 文件清单/tar 内。** 名称与 SHA 见 `audit.json.imported_tools_outside_execution_archive`。本次只证当前文件等于执行 Git 提交字节，不能追认为执行当时已 pin。`complete_transitive_import_runtime_pin_verified=false`。这是本次独审揭示的来源覆盖缺口，不修改原 603 清单、不重施技能；未来执行应纳入实际有界导入闭包。

## 音乐证据范围

原 MP3/manifest/generated JS 与部署资产 SHA 核同，057→101、未转码。原报告记录同一实际 entry 888 的 playing、rate=1、readyState=4、paused=false，currentTime=0.207262 / duration=80.047188。前后完整资产及零额外 POST 已核。仅接受该有限播放记录；本次未独立聆听、未验整曲/Windows，也无独立播放 wall timestamp，不扩大为音频全流程验收。

## 可复现产物与保留

`audit.py` 为纯本地重放脚本；`asset-replay.json` 保存历史桥、两份业务 proof、10 次完整资产与尾部证明；`auth-replay.json` 仅安全认证结果。运行方式：`python3 -B var/t1512/audit.py`（当前必要依赖须继续保持脚本核定 SHA）。

首次 `audit01.log` 在“所有实际导入模块必须属于原 runtime source map”的断言处失败；其原脚本保留为 `audit-before-import-closure-check.py`。修订仅将确实遗漏的工具归类为 Git-only 来源，并显式输出未完全 pin；`audit02.log` 为有限重放通过，未把原失败覆盖成通过。

未验/仍欠：effect、completed recovery、save/persistence 均 false；全局生命欠项保持。没有证明服务器隐藏效果或持久化，也没有新的恢复/保存动作。
