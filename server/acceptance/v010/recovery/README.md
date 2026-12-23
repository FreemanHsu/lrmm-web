# 旧档升级、工坊交易与异机恢复

2026-12-14 至 15，上海时间。独立候选的清单 SHA-256 为 `1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3`。运行目录全新创建。以下均为本轮合成资产。仅在 [升级脚本](upgrade.py) 限定的工作树中复验，`INSTALL` 指向与清单匹配的独立安装。未使用试玩存档，未开放局域网，未接替 v0.9 服务。

## 自研 v0.9 副本

输入为基线 889a1420 的合成 e2e 归档，SHA-256 `38f972e900f4fa1e46fed304438d19de5acb4e223d3594688e9997af52dcfe95`。8 个账号，6 名角色，2,850 GP，30 条回执。无战斗或野宠实例。存量宠物与装备字段兼容另由领域测试和新资产样本覆盖。私有目录 upgrade-xallf5hd 验证两次独立恢复，升级及回退路径分别 4.841、1.628 秒。

第二次 upgrade-hi8iej_i 含重放。新建空库恢复后检查环境、迁移 13、规则 15 和原内容。候选执行 inspect、activate、再次 migrate 后迁移为 15，规则 16。33 表的计数及行摘要全相同，新增复活和收集账为空。再由独立验收进程通过同源 store.Lookup 逐条读回 30 份原回执，核对全部字段。对 9 份 game 回执逐次取得新租约，在 CommitGame 边界重交原请求标识和摘要，均返回 REPLAY。改动摘要后均返回 ID_CONFLICT。释放租约后仅 login_leases 摘要变化，业务表无变化。这里没有重发已过期的 HTTP 身份。最后用同一份 v0.9 快照恢复到另一空库，核对原指纹和原 33 表。两条路径耗时分别 5.861、1.463 秒，不含编译。没有在新数据上直接降版本。

```sh
export GOPATH="$PWD/var/s1/go" GOCACHE="$PWD/var/s1/buildcache" GOENV=off GOPROXY=off GOWORK=off
A=server/acceptance/v010
D=var/v010/s86
P=1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3
python3 -B "$A/audit/audit.py" render server/content/v010.json server/content/equipment.json > "$D/recheck.sql"
python3 -B "$A/recovery/upgrade.py" "${INSTALL:?请指定已核验的隔离候选目录}" "$P" server/content/v010.json "$D/recheck.sql" --replay
```

## 制作、合成和交易

[复跑工坊](../workshop/README.md)。Chrome 159.0.8154.58。开发机独立候选 18974，标准规则。普通新号 workshop-zfj_h__3 由 Lv1 至 8，277 杀、84 铁矿，完成 401 和两本配方书。取消预览不扣费，制作模板 230 一次，强化 21 次，成功 10 次，失败 11 次。工坊支出共 1,410 GP。+6、+7 各失败一次，两次无装备字段改变，核账中的 enhance_without_delta=2 由此产生。+8、+9 分别失败 2、3 次。+10 前四次为 20%、30%、40%、50%，均失败且保持 +9，第五次 100% 成功。制作、首次强化和 +8 起所有强化主动丢弃响应，再查回执。

2+85 首次按 80% 成功，扣 100 GP，获绑定 53，实际 Lv7、力量 +1、个体 +3%，技巧 +1。主动丢弃响应，回执恢复一次。重登后核对实例、图鉴、技巧和装备加成。该号没有触发合成失败，失败保护与第三次保底参看 S8.4 的独立证据。停写重启前后 97,547 条操作核账一致。

再开接收账号，两个 Chrome 上下文。workshop-tob3i2mc 先预览回售并取消。绑定 53 不能选中，+10 头罩、232 野宠和 3 GP 一次交付，双方回执一致。接收方同装备实例，同宠物实例、等级、经验、力量和个体 +6%，图鉴解锁。转账在总入和总出各增 3，无税。至此三角色，含[自然 Lv50](../play/RESULTS.md) 角色。

## 从异机副本恢复及继续写入

1. 源服 observe-77aor98i 对每角色比对 31 项投影。停写，零有效租约，执行 [只读核账](../audit/README.md)，保存 traded.json。01:55:09.736 创建归档 `b-20261214T175509Z-e4d9088870a0d23d`，数据库 SHA-256 `a58482d2e39480c3bbfd62068f3f705aea1184804e51f1c16a324bbec8f3ba57`。从快照到源服停止无后续玩家写入。
2. `node server/acceptance/v010/recovery/sealed.mjs "$archive"` 只接收指定开发机合成服的三人快照，按两个文件的长度、包、环境和摘要校验。一次性 AES-256-GCM 密钥保留在本机独立私有目录，绑定清单和归档名。经校验主机身份的 SSH 将密文独占写入 mini 本次 var/s7 下独立子目录，另一次连接读回，校验后解密到本机 sealed-v3cU7g。密文 7,261,665 字节，SHA-256 `27616ceeded1caeab5f769d0fe19eb8e4adaed3ce60148c0cc8e706852203823`。上传 0.352 秒、含取回验证共 0.664 秒，落到异机时距快照 13.814 秒。密钥未发往 mini，只有密文无法恢复。此为受控演练，未配置正式密钥托管。
3. 第一次调用 restore 时传入源目录，记录为本机对照 restore-final-43pkzxg1，5.655 秒。第二次明确以 sealed-v3cU7g 下取回的两个文件为输入，另建全新安装和空数据库，restore-final-5doqq0oj，恢复 5.745 秒，含准备与核账 13.769 秒。两个时间均不含人工检查和游戏重登。用 [offsite.restore](../soak/offsite.py) 核对停库、socket、数据目录和 20 张表及规则摘要，留存恢复结果。
4. 从无 var 的干净包另开安装目录，执行 [prepare 和 adopt-restored](../../../deploy/README.md)。确认零租约并停止本轮开发机源服，单独启动恢复服。重登入服前再核对 traded、recovered 和恢复时的 ledger。三份一致，97,550 条操作、3,711 杀、212 次拾取、40 个核心、GP 总余额 177,000，42 项检查无异常。
5. 用 observe.py 读回同三人并比对源服，三份各 31 项一致。只有接收方在恢复服通过正常控件领取一次新手 1,000 GP。continued 比 recovered 只增一次领取、一次操作及 1,000 GP 流入。对应 progress、character_assets、gp_ledger、receipts、reward_grants 五份摘要变化。重启恢复服后 durable 与 continued 完全一致，97,551 条操作。再登录 observe-v93twith，三份均与 observe-r4fy8s4a 的写后值一致。
6. 额外新号 amber-_ve0nmfa 在恢复服另验 [增量](../admin/README.md)，与前三名恢复对照隔离计数。完成后零租约停止该副本，开发机原候选仍保留三名合成角色及备份，未被覆盖。要撤回时可以回到未改的源快照。此举不会自动包含副本新增进度，实际放开写入后的版本必须先保存增量并另做迁移决策。

本次开发机原件可在树根用 `python3 -B server/acceptance/v010/recovery/proof.py` 只读复核，不需要玩家或密钥。含原始数据、未脱敏账目、凭据与本地密码文件的目录均不提交。mini 作为源端的连续备份与异机复原另行统计，不能从这个快照外推其他时间点。
