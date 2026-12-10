# T1396 · 普通染色家族808最后一色

基线0dc9b24b；最终共同基线以root发布本合同的实际HEAD为准。原807购买T1377 failed、接续T1387与所选保存T1390各自原证保持，不重购807或重放染色。新任务仅808“橄榄绿染色药-头发”普通购买及23017→22176，完整1707原行/当前配置以T1392/T1394为准，当前配置尚未实查不得启用provider。

当前最后完整856/111/(162,107)，slot2/1707120702、type0/appearance0/Lv20、空装备、GP7982724、SP8、色23017，六宠全口袋无active，8326全部字段/10800，原技能1lv2/8、2lv1/3、3/4/8lv0；源13已空且无807/808。T1390保存只所选字段，完整新fresh仍须独立核所有原资产/新原包。当前offline857/完整close856，游戏/console都released；PID/epoch不能直接当未来权限。

复用当前NPC66/111普通目录/报价/first-empty单购模型，原T1377的808 slot2/15只是历史；未来fresh当前9C必须完整保留重复行、当前身份/税100/正报价<=500GP/quantity1。新购入实际首空由真实85给出，不硬编码源13。可用现approach在本图最多12段真实普通移动；不NPC283、不切图、不回城或学习/穿脱/宠物/其它经济。300秒，唯一808购买、正常shop close、现背包预览取消→唯一84/FC22176+85清源、精确0:0:0:22176原图、硬刷新零POST、一次完成态恢复、正常退出。未知/部分/拒绝不重发。

接口仅闭合807/808家族：既有Dye807Assets(fresh,rows,*,prepared=False,item=807)，item真int且只807/808；item808时prepared必须False，固定初始111/色23017/GP7982724且无808，两entry，零NPC/切图，仅本图move/shop/dye/resync。默认807及prepared807语义保持。purchase_proof/dye_proof增加keyword item=807，闭合808时固定商品808/旧色23017/新色22176；拒任意ID/颜色/账户，不能把807当前配置metadata套作808。旧raw/proof仍在其执行源隔离可复现。

现test_dye_item_live新增显式run808(x,raw)，内部_Dye807Flow可接固定item=808并复用正常purchase/dye/cancel/candidate/finish；不提供任意商品CLI，不调用transfer。root钩子仍dye807_boundary fresh/resync_before/recovered，root单独实现这一已审固定808外壳。候选before/after/body/request_count原样留存先于proof，不能把未验证候选视为成功。heartbeat沿T1385真int/非负/单调/300秒11上限（任务预算，非游戏规则），只已证新连接恢复reset；其它真实opcode/旧epoch与完整资产严格隔离。

T1397 provider文件归属gateway/shop_purchase_profile.py、tests/unit/test_dye808_purchase.py、自己task；独立ordinary-808-v1/808原row与实际T1394完整27列配置（先待结果），旧77profiles输出逐字不变，无UI/session/政策扩展。
T1398资产文件归属tests/browser/dye807_assets.py、tests/unit/test_dye807_assets.py、自己task；复用所有原entry/raw/PetLifecycle/46去重/完整owner/44/六宠及请求前缀证明，仅闭合item模式差分。
T1399 flow文件归属tests/browser/test_dye_item_live.py、tests/unit/test_dye807_live_driver.py、自己task；旧806五函数逐字保持，807旧两入口不扩大动作。

每个子任务独立codex分支与规定worktree、独占var；共同合同/集成/cache/实际租约和服务只归root，无子agent游戏/SQL/网络/服务/凭据权限。新worktree无配置/cache不算回归；依赖可用明确冻结单文件副本作离线组合，不读并行活动草稿。窄测需原包/真实模型与候选缺证失败、旧77输出、闭合ID/颜色/源/报价/计数守卫，合成不冒充actual。交付提交后停止，root顺序审查/组合/加载/真实验收和所选保存。
