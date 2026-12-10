# T1299 · 既有879两阶段流程

共同基线 `da46169f6a6c8bb13ee490919bc6210eaf16717e`，分支 `codex/t1299-refined-agility-live`。遵守T1299/T1293/T1297/T1298及其必读；只改现driver、新agility窄测试、旧strength测试三处缺能力反例及本文，独占var/t1299与冻结依赖副本。无新CLI、driver栈、认证或运输；未运行main、浏览器、网络、HTTP、SQL、服务或实际游戏操作，未读凭据/共享缓存。

新增封闭 `AGILITY_PROFILE`=`refined-agility-stone-879-v1`/879/16/1、`AGILITY_SOURCES` 与 `AGILITY_EXTRA`。后者绑定T1296当前配置、T1284原证及新合同，不借878 current报告。879严格七能力，旧876允许4–7、877允许5–7、878允许6–7精确前缀，legacy875保持；未知880/重排/重复/bool拒绝。104个函数签名均保持，除7个封闭扩展函数，其余方法AST全同，特别原recover的 `window.worldPreview` 等待及完成态一次恢复保持。

沿既有 `refined_acquire`/prepared 两phase。取得仅057普通201→879各一次，NPC33≤2500、NPC57≤500万，动态当前目录/首空/完整报价与真实OrdinaryPurchase 85+BE；600秒/24段总移动/各商人12段、open/close各4、buy2。prepared只唯一普通201/879，600秒、零移动/购买/回城/切图；一次C3完整材料85→C4→目标85、固定16/1才可硬刷新及一次完成态恢复。取消零POST，partial/unknown/矛盾停止，root独占cleanup。原三附加201 2/1、4/1、8/1及全部资产由真实helper保护，原时效门不改。

root私有 quote/prove 复用需要 `evasion=True`、`deepcopy(AGILITY_PROFILE)`、`deepcopy(AGILITY_SOURCES)`，其余rows/report/last_result等既有依赖不变。evasion仅为保留的双采购分支标志，不能替代精确profile/sources。公开接口和四键receipt保持。

有限验证：新10+旧30共40项通过，`var/t1299/frozen-01.log`。真实模型与helper来自root通知冻结的四份副本；`run_frozen.py`先后逐SHA验证，并显式注册模块，避免_paths重排导入旧helper。另直接调用T1298真实 acquired/prepared/enchant 两phase资产检查。既有T1198假Owned/Page以及入图/source-attestation/NPC查找隔离边界保留，**生产模型及资产门未mock**，原包均明确synthetic运输而非真实RX。

覆盖两phase正常调用、两普通购买顺序/目录非选中行变化/缺BE、动态首空/价格税率、源数量1/多件、完整三原包/UUID/错option1/2/4/8及固定2/3/4拒绝、三份旧附加201逐项变化拒绝、shared能力撤销/完整预算、禁止路径、取消/硬刷新/一次恢复与未决不续。旧strength缺能力反例从pop改为明确仅保留5项，避免新增合法第七能力使pop不再撤销878；没有删除旧断言。

原失败 `dependency-before-01.log`：基线后端只有六能力，新9项中的7项被真实能力门拒绝；保留为依赖未齐记录，不宣称产品回归或绕门。旧兼容30项先于冻结通过于 `old-compatibility-01.log`。随后增加一项三旧目标逐项保护，并于完整冻结依赖下40项首轮全过。`preservation.json`记录AST/签名，`manifest.json`记录全部交付、依赖及日志SHA。

冻结依赖：enchant_profiles.py `7d5ab09ec6e88c4ebc48150a6e6247de7c92b71ef5941922f8c49cec425e0b1d`；enchant_purchase_profiles.py `ab2365b97bef3819d7c1f7e3e53a28511a6f13366b773eaec426a39dce507d24`；refined_attack_assets.py `9092d650701007a39ce8d04a9d4807471b438e873307c74ea885e7b0efc9b70b`；test_refined_agility_assets.py `ceadfa58070126483d431e59896a53e76947d8c80562bab37c52e6cf7c64d206`。副本不提交、不改产品/helper。单提交停止待root顺序集成；离线通过不代表879实际购买、施用、恢复、保存或收益，旧878已验消费不可重放，全局宠物生命欠项保持。
