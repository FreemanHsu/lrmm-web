# T1471 独立主人2/lv7 → 活动宠 UI 候选

只写 var/t1471，无公共实现/共享缓存修改，无网络、游戏、SQL、浏览器或服务动作。合同 T1468 及 T1467 复用审查；root 更正 busy 为现有 UI 一致的只读 getter。候选 JS 和独立测试已冻结通知 root，DOM.html 仅接线建议。

## 实现与接线

`new OwnerPetPositiveUI(view)`，view 提供现 `live` 与 `ownerPetPositiveGate()`。公开 `sync(state, stream)`、`event(event, stream)`、`clear()`、busy getter、`select()`、`confirm()`、`cancel()`、`paint()`；另静态导出 `validCapability/validTarget/validOperation` 供根组合检查。七 DOM 节点均为 owner-pet-positive- 前缀的 target/select/confirm/cancel/preview/status/results。

只接受完整固定 PROFILE、online/ready、当前主人身份/entry、完整唯一2lv7、主人存活且MP≥60、完整当前活动宠六字段、存活current stats、真实权威静止8格、无移动/战斗及共享gate通过。target选择不读取口袋origin为当前active位置。全部预览本地只读；目标、MP、位置、能力或上下文变化即撤销预览。

确认后唯一 `/api/skill/owner-pet-positive`，精确四键 epoch/request_id/expected/target；发送期间锁定，没有补发逻辑、私有身份或外部profile字段。只有完整 `result_observed` 双证显示“已收到成功回复，主人消耗60 MP；宠物增益状态暂不可确认”。effect_observed必须false；不接受confirmed，不预测属性、不建宠效果或duration倒计时，不调用旧自用动画。共享4.5秒仅静态说明，实际CD由后端核。

收据绑定epoch、stream、owner身份、entry、六字段target、请求ID与expected MP。终态锁存，晚HTTP/SSE不降级，换代宠不接旧成功；当前flight的旧目标最终unconfirmed/conflict可展示并锁住，至新entry恢复。`clear()`和同entry transport refresh保留未决归属；旧HTTP不再影响新serial/stream；新epoch/entry/map/owner退休旧请求。历史prior_session只展示，无施放/自动重发。一次只读 live.refresh用于不明结果；不调用resync/login/退出。root仍拥有能力/SSE/双向busy/actionUIs及正常页面集成，旧快捷栏2/self入口没有修改。

## 有限验证与原失败

- `js-01.log`：首稿2/10通过；预览使用pet name覆盖context owner name，导致current校验立即撤销预览。原稿 draft01 保存，改为独立ownerName/ownerType。
- `js-02.log`：10/10通过。
- `model-public.py` 仅导入已冻结真实纯模型4511aca3…，生成10条明确synthetic轨迹；epoch/started_ms是会话元数据替身，无游戏请求。覆盖双序、自然上升后扣60、非1、已消费非1、成功前缀后矛盾回复、错下降、maxMP变化、partial timeout、重复成功回复。
- `js-03-real-model.log`：10/11通过；纯模型允许pending raw1随后raw0→conflict，初稿UI过严保持raw1。原稿 draft02 保存；只对该conflict允许raw结果变更，终态仍不可改写，回归也纳入默认测试。
- `js-04-real-model.log`：最终11/11通过；JS语法检查通过。默认10组用例不依赖var模型文件；组合第11组由显式环境变量启用。

```
OWNER_PET_POSITIVE_UI_SOURCE="$PWD/var/t1471/candidate/web/owner-pet-positive-ui.js" \
OWNER_PET_POSITIVE_MODEL_PUBLIC="$PWD/var/t1471/model-public.json" \
node --test var/t1471/candidate/tests/js/test_owner_pet_positive_ui.js
```

检查包含三槽/六字段/取消0POST/唯一POST、完整准入反例、8格边界/位置变化、严格public、终态与证据单向推进、目标替换、旧HTTP/stream/epoch、同entry刷新与新entry历史、未知错误不重发、不输出异常秘密。DOM与网络是可控替身，未运行Chrome，不声称产品或实服已验收。所有原失败与来源、最终文件逐SHA保留，后续根浏览器/真实session组合由root执行。
