# T1395：固定 808 配置外壳有限差分审查

结论：本范围未发现确定阻断。当前外壳与原 807 固定查询外壳的差分符合 808 独立配置核验目的；未执行任何 wrapper import、main、--check、attest 或 SQL。PINS 尚未生成，最终 pins 内容及 root 后续现场核验不属于本次亲验。

## 原行与查询

`var/t1394/matcher.py:2–4` 的前 22 字段与 T783 原 808 item 行逐项核同：808/2/200 后 19 个零；末五项为 item_count=1、effect_count=1、effect 5/200/22176。字段顺序与 schema.json、expected.json 一致。T783 证据 SHA、原行 item/effect 字节 SHA 与 T1392 摘录核同；原 item offset 102823、effect offset 32865。

query.sql 与 T1392 草案一致，亦与 T1367 旧查询仅三处 807→808 的替换一致。只读 S_Data.s_item / s_ItemEffectiveData，固定 WHERE idx=808、LEFT JOIN 全部该 item effects，两个 COUNT 不按期望值过滤，LIMIT 2。缺 item 导致零行；缺 effect 导致计数 0/COALESCE -1；任一表重复会令计数不为 1 或返回多行，严格 1×27 真 int matcher 拒绝。NULL 不被零填充误收；未扩大到账户、角色或资产查询。141 个有限类型/字段/形状反例拒绝，正确原行接受。

T1392 的历史 epoch853 NPC66 目录确曾列两个独立 808 槽（2、15、base100），其缓存精确目标 22176 有既有核验。这里只复用该已归档证据，不重跑缓存或业务；历史供货、原 price200 和当前配置是三种不同证据，不能互相替代，也不能据此声称 808 已购入/施用。

## 外壳差分与新来源

- `var/t1394_current_configuration.py:21–25` required pins 明列新 matcher/query/expected/schema、T1392、当前 T1387 attestation 外壳及 T1390 保存/释放/末态。已 pin 保存报告中的全部 608 个 source SHA 在动态 module 调用前核验；本次也逐文件核同这 608 项。
- `:31–37` 最新 T1390 complete/console logout/source/evidence/offline 稳定均为真；released lease 的 result SHA 精确绑定该保存报告。末态确为 offline857 / complete close856，角色顺序 login、manager、zone。外壳调用当前 T1387 attestation 并逐字段核此末态；本审查没有调用 attestation，也不声称当前现场新鲜。
- `:39–43` 前后来源集合含 pins 文件本身；--check 在凭据和唯一查询调用前返回。查询内容同时受固定正文 SHA、模块常量和 query.sql 相等约束；无任意 ID/SQL 入口。
- `:44–55` 输出与租约须不存在、console 上限 1/retries 0；只有一次 run_fixed_query，allowed_queries=(query,)。凭据只在该实际调用前加载，本审查未读取凭据文件。
- `:56–67` 查询异常仍走原 finally attest；complete 与 release 的布尔门和原 T1372 AST 完全一致。只有 console 正常退出且现场/源/证据前后稳定才释放；匹配失败不得标 complete。原 transport 的未知超时不保证 console 正常退出，不能将 socket 关闭称为保存 ACK。

## 检查及保存材料

`check-02.log` 六组有限静态/纯函数检查通过。`check-01.log` 的 StopIteration 是本探针将 sys.argv[1]=='--check' 错认成列表形式；只修探针，原 check-before.py 与失败日志保留，不是外壳失败。wrapper-reviewed.py、wrapper.diff、source-sha256.json 保存本次确切源码及差分。

冻结外壳 SHA256：`48a473a9c31fa1225a53d723956677cb25fc5ddccdc162c87a7ee5deac2f095e`。
查询正文 SHA256：`b6cb5fe1e458b5fa3c49c974a098a9d09094f68c8e7f9519d4da875f49aab7ff`。

完成有限复审即停止；当前 808 配置是否核同须由后续唯一实际 SELECT 决定，不包含玩法、收益、保存或 Windows 视觉结论。
