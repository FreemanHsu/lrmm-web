# T1397 · 独立普通 808 购买 provider

基线 e18f142c2fd9c33f38e89cd5b06ad5c46f027e7e；产品共同基线728c8474，之后仅证据/文档。按 T1396 仅增加 ordinary-808-v1，不改 session、API、NPC 政策、UI 或缓存。

## 实现与依据

`gateway/shop_purchase_profile.py` 新增独立字面量 808 profile：完整 22 购买字段、raw_max_count=0→max_count=1、普通新记录五 aux 均零，明确 T783 808 原行 offset102823、源表/server SHA 和 T1394 独立当前配置证据。没有从 807 profile 继承或套用其当前配置 metadata。去掉新增 808 赋值和模块文案后，原 provider 全 AST 完全保持。

当前配置只读实际档案 `docs/evidence/t1394-current-configuration01/t1394-current-configuration01.json.gz`，压缩 SHA `9f9b1c238b286096aeccea20cebe08233d3210aa32c0144dcde4adf9e80d6fc9`，解压 SHA `9d8c249cc8fc4d09ff2a85654d7313b800ecfc836eb1ff3c8c87c0a6adae6ef9`。27 列为 `[808,2,200]+[0]*19+[1,1,5,200,22176]`，完整22与唯一effect直接逐字段对照T783。配置不代替未来当前9C供货/税/报价；provider不写目录槽、固定交易价格、NPC或颜色字段。

## 有限离线验证

新8项首轮通过，包含真实 OrdinaryPurchase 和 Standalone.api_post/on_packet 内存链：动态重复808目录槽保留、当前137报价而非原配置200、首空袋1而非历史13、完整85与BE双证及两种观察顺序、错aux/非目标记录/余额/槽/堆叠拒绝、缺证与新68不补ACK、重复request不重发、类型/税/数量/未知商品拒绝。所有交易事件均 synthetic，不是808实际购买或染色。

旧77个完整profile输出逐字保持，规范序列 SHA `fc3d44a9f2aafe2640b8ae5a03f43805705b3fc4662f92706b6b6ae31c98108c`；返回嵌套字典隔离保持。新8、旧807、provider、purchase模型/session/integration、enchant购买、ordinary family共88项通过。完整输出在 var/t1397/related-02.log，调用命令在 commands.json；git diff --check通过。

root额外授权两个旧测试文件各3处必要枚举调整：test_dye807_purchase先移除新808再保持旧77/原76 hash，未知808改809/810，原unsupported API项改809；test_shop_purchase_profile未知808改809、两份精确全列表追加808。其余行为和旧hash不变。新增支持后旧断言原两组各2失败已保留 old-enumeration-01.log / old-profile-enumeration-01.log，不将正常扩展误称产品回归。首次独占var写入被沙箱拒绝，获准工作树权限后继续，记录sandbox-first-stop.log；未触游戏。

## 冻结交付与边界

唯一产品文件 SHA `9398d2f80bb24137aafc6c86ce0fd4d8949181904d04c1dd031a7d319ded3526`，已先通知root/T1398/T1399复制独占依赖。source-sha256.json/checks.json/manifest.json及原失败均留var/t1397。只读适用/父级AGENTS（/Users/jun/.codex/AGENTS.md为空），无目录内额外AGENTS。

本子任务无SQL、网络、游戏、浏览器、凭据或服务操作；当前配置来自已归档实际，购买/染色首次真实流程仍由root后续独占执行。本提交仅待root集成验收，不声明808已购入/施用/保存或视觉/收益一致。
