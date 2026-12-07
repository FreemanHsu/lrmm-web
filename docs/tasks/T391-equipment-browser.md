# T391 · 普通装备穿脱离线 Chrome 正常页面验收

2026-12-07，在主集成工作区对 `6de777c4b75dae31b0a92a42e7e41f36ee14c8b8` 前端执行；T388 `52a7d21` 已集成为 `fe24d18`。仅新增 `tests/browser/test_equipment_offline.py` 与本记录，未改生产、既有测试、配置或缓存，未提交。root 当时独占修改的 `gateway/standalone.py` 和 `docs/CURRENT.md` 不参与本测试。

## 执行结果

```sh
.venv/bin/python -B tests/browser/test_equipment_offline.py --output var/t391-equipment-browser-05
```

输出必须为尚不存在的 `var/t391-equipment-browser-*`。默认只读本库 `web`，可用 `LRMM_WEB_ROOT` 指向已有完整只读页面资源。复用 T382 随机 loopback 静态服务和浏览器隔离结构；未复制历史研究或重跑已有22组合成单元。

成功证据为 `var/t391-equipment-browser-04/report.json`：Chrome `159.0.8154.58`，7组通过，3.535秒。60个静态请求，对应61份源码/资源/测试文件摘要前后稳定；console error、pageerror、被拦截请求均为空。5次内存POST全部Promise结算，17个合成事件，一次内存快照读取、一次内存EventSource恢复。报告保存请求体、事件、断言组、源文件与截图SHA。

## 正常页面实际步骤

1. 点击正常“背包”入口，选择装备并检查等级不足、角色类型不符、装备槽占用、满背包禁止脱下；满背包仍允许穿上预览。上述每次取消均零POST。三profile只是合成能力字段，不是实服配置重验。
2. 通过正常商店入口先选择合成商人90，以建立共享按钮可用的前置状态。返回仍展开的背包，预览9004非零附加 `8/10`、协同 `194/24`。确认双击仅产生一次equip，精确五字段及完整源8字段；请求不预测资产，共享商店/转移锁生效，收起再打开背包不撤销或重发。
3. 经真实 LiveConnection → world-player → GameplayUI reducer 投递合成 `inventory_delta`、自身 `equipment_delta`、`player_stats`（85/8A/BC03的公开投影），背包、装备、外观、HP与14项stats实际更新。无操作收据及错误request ID均不能确认；匹配confirmed收据才显示“装备资产与角色状态同步”，迟HTTP错误不改写确认，不触发刷新，共享按钮解锁。
4. 390×844视口从已穿装备选择9004脱下；当前等级1、type能力false不阻止合法普通脱下。四个选择/确认/取消控件可滚动到达且横向在视口内，document scrollWidth=390。双击只产生一次unequip，精确四字段，未带客户端目标背包槽；合成服务器指定槽0。双资产/BC reducer更新且HTTP声称confirmed时，assets-only收据仍pending；完整匹配收据才确认并解锁。
5. 新epoch替换前发一次装备请求，再投递旧HTTP、旧epoch收据/资产及旧generation收据；新页面入口、库存和装备不受旧结果影响，无刷新或重发。
6. 当前epoch的HTTP未知触发生产 `live.refresh()` 一次，只读 `/api/state` 与恢复EventSource均在内存。history优先找到本页请求的unconfirmed，不能被另一tab最新confirmed覆盖；重复unconfirmed及矛盾confirmed不能改写终态或再刷新，控件保持锁住，无请求重发。
7. 新entry后经正常NPC关闭按钮发起兄弟操作，close SSE先于HTTP时装备选择器仍禁用；真实HTTP finally完成后立即恢复，不额外发事件、不手动调用paint。无paint递归或浏览器错误。

## 截图与失败留存

成功目录 `var/t391-equipment-browser-04`：

- `01-desktop-equip-preview.png`：正常背包9004穿上预览及非零附加。
- `02-assets-bc-no-receipt-pending.png`：合成双资产/BC已投影，无收据仍等待。
- `03-matching-receipt-confirmed.png`：匹配收据确认，商店共享按钮恢复。
- `04-narrow-unequip-preview.png`：390px脱下预览、服务器选空格说明与可达按钮。
- `05-narrow-unconfirmed-readonly.png`：390px未知结果只读恢复后仍锁定。

已实际打开目视检查02–05，红色 `OFFLINE / SYNTHETIC / NO ACTUAL EQUIPMENT OPERATION` 标识清楚，预览、状态和按钮布局可读。只插入合成横幅，未改生产样式规则。

保留所有早期运行记录：`-01` 在沙箱内随机loopback bind遭 `Operation not permitted`，经工具自动review仅为此离线命令申请执行权限；`-02` 的测试未预选商人却断言商店按钮应启用，修正为正常页面预选；`-03` 的夹具误把两个可同时展开面板当成互斥，点击背包toggle反而隐藏，改为仅隐藏时打开。`-04` 完整通过。两次失败均为前置夹具问题，未删除断言、降低产品要求或修改产品；失败截图/报告原样留存。最终测试额外记录失败traceback便于复现定位。

## 真实性与清理边界

真实本机Chrome、正常index/world-player/LiveConnection/EquipmentUI及reducer；全部角色、背包、装备、能力、HTTP、snapshot、SSE与结果均为明确合成。这里的BC03是公开事件投影，不是实际BC报文解析或实服回包。未验证真实88/89、真实拒绝、宠物全部属性效果、TCP断线、落盘或重登恢复，不能宣称普通装备实服验收完成。

仅创建随机127.0.0.1静态GET端口（明确排除18800），浏览器route与服务端限制静态资源；API、非GET、外部请求、WebSocket、XHR、beacon及未配置fetch/EventSource均阻断。未访问真实游戏、SQL、凭据、外网或既有进程，未生成/改写缓存。此隔离仅陈述脚本范围，不声称全操作系统网络审计。

各轮自建浏览器和静态server均已关闭；无独立worktree/临时任务分支可清理。本任务完成即停止写入，交root核验集成。必要证据在主库独占var目录，不留在子worktree；里程碑清理须保留本报告、成功report和截图/源摘要，并留存失败经过。用户最新重心是完成可玩入口、权威结果和异常闭环，本任务已按该单位收束，不扩张成低风险重复调研。
