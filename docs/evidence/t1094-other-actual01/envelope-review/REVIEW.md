# T1094 候选交付：仅根封装，不执行

候选 `t1094_other_cast_root.py`，配套 `t1084_self_cast_root-compat.patch` 与 `t1082_observe_slot2-compat.patch`。主库未改，没有prepare/execute、HTTP、Chrome、进程或实服操作。root完成独审后才能复制与应用；本目录不是实际运行档案。

## 冻结接口

- candidate：var/t1094_other_cast_root.py；runtime/lease：var/t1094-runtime01.json、var/t1094-lease01-active.json。
- baseline：var/t1094-baseline-report.json、var/t1094-baseline-proof.json；复用现positive_reference，使用完整proof/SHA/正常关闭绑定。root的766+独立767关闭组合明确not_new_session，不把旧failed报告改成功；新入图仍必须在一小时内逐资产核对，超时停止。
- deployment：var/t1091-deployment01.json；purpose精确为 `T1091 load pet18 other-pet backend, own loopback only`，不冒用T1082。
- out：var/t1090-pet18-other-actual01；唯一入口仍原positive_main/positive_run的 `--positive18 --other-pet`。不新增登录、导航或游戏驱动。

## 两个兼容补丁

1. RootPositive.state只把与当前anchor完整body相同且path对应的请求纳入sent，再要求恰好一条。默认automatic_cleanup_path仍cast，旧recall覆盖仍有效。新RootOther的路径property来自当前已审dispatch anchor，因此第2次同路径不同槽也可证明归属；重复同body、未派发anchor均不采用。沿原auth_progress/精确origin_close/adopt/cleanup-only/close，不复制恢复栈。
2. loading.local只增加expected_purpose关键字，默认原T1082字符串，其他逻辑逐字不动。新候选显式传T1091真实purpose。两个原文件已逐字保存在 `.original`，指纹见manifest；root应用前应把原运行版本留在正式历史档案，不能以改后的var冒充旧实际源码。

16MiB读取使用现var/t1091_metadata.py：build_session先核lease/runtime的明确固定整数上限和源码SHA，再用partial绑定共享m.metadata。explicit和automatic两调用点自然使用同一绑定，历史mfile不修改；默认reader仍2MiB，超过16MiB仍停止。

## 业务guard

复用RootPositive/make_session的归属、双次prewrite、低层固定body/UUID/source guard与原close。新覆盖仅约束顺序：5→active0、1→active1、一次other18、active1→首空1、active0→首空5、一次post_resync。严格当前source/target、两generation、六字段意图、scope/cell，任一步实际拒绝或未知都不能进入下一业务阶段。

lifecycle_proofs用真实PetSummon/PetRecall public生成的receipt对照，通过exact request_id/epoch/源generation/活动槽/口袋槽和唯一before/after快照、两全宠SHA绑定；两次证明数组必须长度与已发请求一致，不能只读最后单proof。每个写前与dispatch重新核完整other资产，不借旧proof放行当前变化。recall/resync还要求当前other receipt、已完成硬刷新、独立原proof验证明确结果，unconfirmed/写前MP基线未证拒绝。

source/lease/runtime/deployment以及metadata源码冻结，lease600秒、业务480秒仍由原driver执行；login/select各1、summon2/cast1/recall2/resync1、close1互斥，移动/复活/其它0。errors/expired仅允许原精确close。自动恢复的anchor冻结每次当前完整body与metadata offset，采用后只能cleanup，不发显式resync/召回/施法。

## 离线验证与范围

`offline_probe.py` / `probe-second.log` / `probe-results.json`通过：六阶段实际prewrite+dispatch guard、真实原reducer receipt字段、两个同路径不同body anchor；错body/epoch/过期/error/缺proof/错误receipt kind/不明结果拒；第二次同路径recall自动恢复且lease过期/errors存在时只logout；无发送/不同body/重复anchor/错role/close不采用；explicit resync状态不污染；共享partial明确16MiB。

此轮probe注入已提交t1090工作树driver，未假装旧主库已集成。源码SHA、auth加载和实际文件offset在probe中mock，目的仅核业务与恢复边界；真实源码/部署/进程校验必须root prepare/execute按候选完成。首轮probe因独立测试树缺历史var/t1060-deployment01/report.json未进入guard，原log保留；第二轮把纯文件hash依赖mock后通过。

root现已集成T1090与T1093。T1093的cast_rows/cast_receipt逐变MP与6E证明仍由正常driver执行，候选没有复制或绕开；probe本身没有cast=True调用，root已计划将TREE改主库复跑。实际执行前应以最终集成源码重建runtime/lease/source pins；此候选的过渡driver_ready仅做接口存在检查，不替代T1093根审或主库重跑。

未发现新的具体阻断；仍需root应用兼容补丁、主库复跑、当前deployment/local核验和fresh完整baseline门。旧763随机失败、765召回后的metadata失败及正常767清理保持原件。交付后停止。
