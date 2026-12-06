# T222 — 单只宠物复活纯协议 codec

2026-12-07；root 分派基线 `436243b`，本任务未运行 Git。独占新增 `gateway/pet_revive.py`、`tests/unit/test_pet_revive.py` 与本报告；未改公共路由、会话、UI、shop_catalog、A4归约或资源。已读 README、CURRENT、CONTRACTS、T219/T206 及现有 shop/pet_control codec 与测试。仅使用仓库内既有静态报告，不读取外部原源、凭据、配置或缓存，不连接网络、console、游戏，不操作运行中进程或资产。

## 已实现接口

|纯函数|输入与返回|
|---|---|
|`revive_open_request(npc) -> bytes`|严格内建整数 npc0..63，固定 `9B npc:u8 00`，3B。npc 是当前图实体索引，不是资源号。|
|`parse_revive_service(payload) -> dict`|只接 bytes/bytearray，严格4B、9C、npc0..63、mode0；返回独立 `{npc, mode:0, tax_ratio_raw}`。|
|`revive_one_request(npc, tax_ratio_raw, pocket_slot) -> bytes`|严格内建整数 npc0..63、tax0..255、pocket0..19；固定 `9F npc:u8 tax:u8 pocket:u8`，4B。|

非法值均抛 `ValueError`，不转型、不截断、不环绕；bool、int子类、float、字符串等不作为整数接受。回复不会保留或修改传入的可变 bytearray，每次返回独立字典。

`tax_ratio_raw` 是百分比乘数原字节，100表示1.0；同一字节在9F由服务器做相等校验，不是另一个独立版本计数器。此模块原样保留包括0/255在内的完整u8域；接受tax0仅说明线协议可编码，绝不构成免费报价或操作许可。没有浮点计算、报价函数、默认税率、宠物列表、假商品列表或成功布尔值。

## 与既有协议的分界

依据 [T219](T219-pet-revive-service.md) 的 `OnCoreMan@080c7ed0` / Contact type4路径，mode0回复没有商品count，只有4B。普通商店的 mode0目录最短5B；专属测试以合法空目录和一商品目录证明 revive parser拒绝它们，同时现有 `shop_catalog` 拒绝4B复活回复，旧实现不变。

打开请求与普通商店都是 `9B npc 00`，二者不能凭请求字节辨别服务；4B回复也没有NPC类型。未来调用方必须凭当前唯一pending service及已核type4身份分派，不能把“可解析”当作服务资格，亦不能通过删掉目录count把普通商店包转成复活回复。非0模式全部拒绝，其他type4服务不在本模块范围。

单只9F依据 [T206](T206-starter-pet-variant.md) 的 `HZC_Request_Npc_Revive_Core@080df950` 及T219税字段纠正。没有全体C7接口、任何直接发送、重试、余额或宠物变更。BE/A4已有解析与被动归约不在此重做；9F bytes本身不能证明已发送、已收费、已复活或已存档。

未来会话仍须独立实现/验证：当次NPC身份与距离、完整源及generation、同epoch与service revision、精确费用与余额、共用资产互斥、单次发送及BE/A4归属、未知结果同步且不自动重发。模块不开放HTTP API或网页入口，不能据此进行实服消费。

## 离线专属验证

环境：仓库 `/Users/jun/Repos/lrmm-web`，Python 3.14.4。

```sh
python3 -B -m unittest discover -s tests/unit -p test_pet_revive.py -v
```

实际结果：17 tests，0.016s，全部通过。固定字面字节覆盖打开、回复及单只提交；再覆盖所有64 NPC与20口袋槽、全部256税值、全部64×256合法回复组合。负例覆盖全部非法u8 NPC、所有非0模式、全部错误opcode、每个截断长度、多余尾字节/重复包、非二进制输入、每个请求参数的非法类型/范围，以及不接受可变mode/quantity/独立tax_version参数。另核bytearray与返回字典独立、普通商店目录与复活回复互斥。所有向量均为离线合成，不是抓包或真实复活验收。

文件 SHA256（报告不自哈希）：

- `gateway/pet_revive.py`：`4fa2276b7d65b92a15fc66796e72c332c100cd5083984755f4df58363b6d1cb0`
- `tests/unit/test_pet_revive.py`：`e5138c621c1c4ff8697a7e0d9dbf9202f76485e120d9869549daf555a9c4b0ae`

未执行全套回归、浏览器或实服测试；未验证当前type4实体、实时税值、费用算法、资金、实际BE/A4、持久化或完整业务接口。有限纯协议实现完成，交root验收并停写。

Root审查并运行新codec+既有pet_control/shop共55项通过；明确编码能力不授予发送，未接API。
