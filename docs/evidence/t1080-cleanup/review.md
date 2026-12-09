# T1080 旧工作树清理前只读审查

结论：八棵旧树均可在完整归档产物、创建并验证恢复 bundle 后清理。本轮没有删除、修改树/分支/附件，没有创建 bundle，也没有操作 main、T1077、T1078 或服务。

审查固定主分支 `codex/1707-complete-client`，比较点 `d3c95cdb0561c3c2751a3f32041eba71d4dc29cc`。八树交付 HEAD 均非该比较点的实际祖先；`git cherry` 的全部 15 条分支独有提交均为 `-`，逐提交 stable patch-id 又与主分支实际提交匹配。不能把补丁等价写成原提交已经成为祖先。

## 每树结论与产物

| 树 | HEAD | 非缓存未跟踪/ignored 文件 | bytes | 结论 |
|---|---|---:|---:|---|
| T1054 | `19d3b3f1a258` | 2 | 3,474 | 归档并 verify 后可清理 |
| T1055 | `270458ea3708` | 134 | 5,224,273 | 归档并 verify 后可清理 |
| T1056 | `4b7dd3a6ba2b` | 17 | 204,199 | 归档并 verify 后可清理 |
| T1057 | `587cf1729f52` | 6 | 5,255 | 归档并 verify 后可清理 |
| T1060 | `ee20ec57ef71` | 19 | 64,954 | 归档并 verify 后可清理 |
| T1061 | `5e3297c1417e` | 17 | 85,802 | 归档并 verify 后可清理 |
| T1066 | `34f6f2984bf0` | 9 | 30,455 | 归档并 verify 后可清理 |
| T1067 | `c180a49e1ac0` | 26 | 1,996,746 | 归档并 verify 后可清理 |

共 **230 文件 / 7,615,158 bytes**，全部为 ignored 的 `var` 普通文件。没有其它非缓存未跟踪产物、符号链接或命中凭据类文件名的产物；未读取凭据正文。tracked `var` 受 Git/bundle 保留，不重复计入这 230 个文件。

逐文件清单包含相对路径、bytes、SHA256、Git 类别，见各 `tNNNN-inventory.json`。同 main 相对路径比较：226 文件 / 7,579,439 bytes 在主库同路径不存在；T1055 另 4 文件 / 35,719 bytes 已在同路径同 SHA。没有同路径异 SHA。此结果不声称全库其它目录无副本；建议直接保留全量 230 文件，不依赖去重。

| 树 | 须保留目录 | 文件数 | bytes |
|---|---|---:|---:|
| T1054 | `var/t1054-checks` | 2 | 3,474 |
| T1055 | `var/t1055-assets` | 128 | 5,093,501 |
| T1055 | `var/t1055-checks` | 6 | 130,772 |
| T1056 | `var/t1056-checks` | 17 | 204,199 |
| T1057 | `var/t1057-checks` | 6 | 5,255 |
| T1060 | `var/t1060-checks` | 19 | 64,954 |
| T1061 | `var/t1061-checks` | 17 | 85,802 |
| T1066 | `var/t1066-checks` | 9 | 30,455 |
| T1067 | `var/t1067-recall-preparation` | 11 | 938,068 |
| T1067 | `var/t1070-recall-source-review` | 7 | 1,005,419 |
| T1067 | `var/t1071-recall-clamp` | 5 | 43,918 |
| T1067 | `var/t1072-cross-entry-pet-wire` | 3 | 9,341 |

T1067 归档必须含 T1070 源研究、T1071 clamp 与 T1072 跨 entry 原包材料，不能只匹配 T1067 前缀。T1061 本结论仅说明已交付代码补丁等价和材料可保留；其模型/before 已验不等于 after 实服已验，未完成 after 实服不是无限保留旧开发树的理由。

## 恢复分支与 bundle 基线

以下 base 均已核为主比较点与原交付 HEAD 的实际祖先。增量 bundle 应保留原分支 ref/HEAD，以对应 base 为 prerequisite；不能只记录主库等价提交来代替原提交恢复。完整原提交及 patch-id 对照另见 `equivalence-and-uniqueness.json`。

| 树 | 原分支 | 原 HEAD | 增量 prerequisite base |
|---|---|---|---|
| T1054 | `codex/t1054-npc300-guidance-model` | `19d3b3f1a258040f0168e382882c6ca7a0f45acb` | `f7194d2c2dcbdc16d7eb7338e47f19700d2bb5d4` |
| T1055 | `codex/t1055-npc300-assets` | `270458ea3708ef896b59ed7fdcae7753fa927a5b` | `f7194d2c2dcbdc16d7eb7338e47f19700d2bb5d4` |
| T1056 | `codex/t1056-npc300-guidance-session` | `4b7dd3a6ba2b44062068dfeaac6a4b451131878b` | `d54954b26586a5354a449280d3220fe25d9a9faa` |
| T1057 | `codex/t1057-npc300-guidance-ui` | `587cf1729f521a54ba2aaf6a976a114b057c4b8a` | `76869cc6564a0de76b9359cbb90ca1d04dfe4f7e` |
| T1060 | `codex/t1060-npc300-live-flow` | `ee20ec57ef7183f53d57405ab244d752ede65fcb` | `554cc102a2381b6de64aa94b428a61f55cadcc5e` |
| T1061 | `codex/t1061-npc300-selected-save` | `5e3297c1417e348bc0a3ed466a3c88b09bb08b84` | `554cc102a2381b6de64aa94b428a61f55cadcc5e` |
| T1066 | `codex/t1066-npc300-slot0-flow` | `34f6f2984bf0877ef385cf0924e00c32409d376f` | `bf193c1f74274f95b33b317fe10371403a63acbd` |
| T1067 | `codex/t1067-slot0-recall-preparation` | `c180a49e1ac0e445877cd77d8ac22ff68f3853c0` | `bf193c1f74274f95b33b317fe10371403a63acbd` |

建议 root 归档顺序：先保存原分支/HEAD/base、附件恢复映射和逐文件清单；将上述全部 ignored 材料复制到保留位置并逐 SHA/数量/bytes 核对；再以原分支 ref 创建 bundle 并实际 `git bundle verify`、核 heads 和 SHA。增量恢复依赖表中 base，须保留其在主仓库的可达性；若需要脱离主仓库独立恢复，可使用包含完整分支历史的 bundle。只有这些实测核验完成后，才解除旧附件及移除旧树/旧分支。

本轮只读结论不替代临删除 fresh status/HEAD 检查，也没有通过进程检查推断使用情况；任务使用边界来自 root 明确说明：T1067 执行者已转新 T1077，T1078 与 main 不动。

## 提交等价明细

| 树 | 原提交 | 主分支等价提交 |
|---|---|---|
| T1054 | `19d3b3f1a258040f0168e382882c6ca7a0f45acb` | `7d48a3467524fc1b601e3bf051ee9ac119be955e` |
| T1055 | `270458ea3708ef896b59ed7fdcae7753fa927a5b` | `3fed5922411b4957af11830c7efa685e19c02cd5` |
| T1056 | `c9f731cc99a6bbab60309b3bcae5047151fc6314` | `7d48a3467524fc1b601e3bf051ee9ac119be955e` |
| T1056 | `4b7dd3a6ba2b44062068dfeaac6a4b451131878b` | `5e37916487b9fc3683cc28e0fb7d0b573aef3c04` |
| T1057 | `587cf1729f521a54ba2aaf6a976a114b057c4b8a` | `afc4a9d84e72fe36b59d2fb5567f0a9710de4085` |
| T1060 | `2b27c31f08f1df1cdf74ddf8dc7ddc9167eca8a5` | `e3f78a35aede69a4a3c1295cc4472c754292c24f` |
| T1060 | `e16bdf1f3e89fc08559628cb0520ad24197f1d2f` | `686eb89c7bd66bf80a4ddfd77719b38a2ebbe82b` |
| T1060 | `ee20ec57ef7183f53d57405ab244d752ede65fcb` | `aa03cb4225cf82604847b2978018af66081e42ae` |
| T1061 | `662449ef1bd0b2d81ec7f1ada395fae5f060108f` | `098a70fa0c94345a318abe0d80da8d2bdb89ca75` |
| T1061 | `ce8606d0ff1a2851eb423e27eba2c244980c3744` | `a45eb45fb78b6f0c8d96e1d8c977661f9ca12725` |
| T1061 | `5e3297c1417e348bc0a3ed466a3c88b09bb08b84` | `35890c332b828557db148cd7b0b5d82498091260` |
| T1066 | `34f6f2984bf0877ef385cf0924e00c32409d376f` | `03590066e5a944f220a795312423e200310854d5` |
| T1067 | `4851eb8c2063a577a118bf1c9cac7f4be1f92738` | `6b11166402f393766406a14ae59b5497b2185cb9` |
| T1067 | `a5e7bb42b50441b7d118263cbcaf73dd2bb7c858` | `4346a8e1fe247caab39839408c44d3cee0b1c0d3` |
| T1067 | `c180a49e1ac0e445877cd77d8ac22ff68f3853c0` | `b801831a66a11e28f498e5766adf14de18045231` |

最终再次读取八树 HEAD/branch/status 均与初次盘点一致、普通状态全空；详见 `final-status.json`。审查范围不包含重新执行业务测试、服务实测或 SQL after 验收。
