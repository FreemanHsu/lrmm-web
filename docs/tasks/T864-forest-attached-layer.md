# T864 · 422/ef810 有限附着层

2026-12-09；基线 `75f79a5f`，独立树 `/Users/jun/.codex/worktrees/t864/lrmm-web`，分支 `codex/t864-forest-effect`。仅新增本任务记录、两个tools、一个web组件、两份有限测试及独占 `var/t864`。未修改gameplay/world-player/HTML、Counter、共享缓存、配置、原资源或公共接口；无网络、Chrome、实服操作。交付后停止，等待root集成验收。

## 已实现范围

固定422/ef810，action1/direction0，六步 `[0,1,2,3,4,5]`，每场景tick 25ms递增一次，150ms循环。不导出AN6/7，不附加音频，不借用主体action elapsed或全局时间。复用T860已归档完整原链，不再次反汇编、不重建基础mh175或全地图。

`tools/forest_attached_effect.py` 校验四原文件完整SHA，复用 `ina.parse_ina_bytes` 与 `fireball_effect.decode_marked_an`；有限核INA六引用、全部8帧边界/31,170记录与无通道溢出，正式包保留原六帧锚点及23,334条稀疏像素。EXE/SCT语义复用相同固定SHA的T860原证；构建不依赖Capstone、不读取本地配置或凭据。

`web/forest-attached-effect.js` 的有限RGB565/裁切核复制自 `web/counter-presentation.js`（未修改，源SHA `093813184490f0d610d143a60fe2c5852a81beacb3893de5da602cfe6dd8c995`）。保留skip不写、记录黑色仍混合、目标绿色低位截断、移位OR后16位store；不用透明PNG或Canvas alpha近似。构造时验证并复制像素数据，外部pack随后改动不会改变实例。

## root接线接口

- 资源脚本：`forest-attached-assets.js`，global `LRMM_FOREST_ATTACHED_EFFECT`，profile `forest422-ef810-rgb565-v1`。脚本同时支持Node `module.exports`。
- `new ForestAttachedEffect(pack)`；无pack/坏profile不绘制，不创建实例。加载完成后由root构造有效层。
- `draw(ctx,binding,pos,camera)`，当前位置和camera均 `{x,y}`；成功返回true，其余false。完整binding严格仅 `{epoch,map,generation,key,entity_generation,resource}`：epoch/generation为非负安全整数，map非空字符串，key非空实际namespace字符串，entity_generation正安全整数，resource仅422。epoch/map/generation/key/entity_generation共同隔离实例。
- 首次成功 `putImageData` 才建立counter0；缺画布、失败读写、完全离屏、裁切区域只有skip、无效位置均不提前初始化。已存在实例绘制失败不清相位。
- `step25ms()` 仅递增已初始化实例，不内部建timer；root接同场景40Hz补步。移动、方向、动作、HP不进入counter；暂时离屏后仍tick。
- `retain(bindings)` 接**权威全量存续binding数组**，删除不在列表的旧身份；不得传屏幕可见列表。新实体代、地图/同步generation/epoch变化均是新实例。`clear()`同步清空全部实例，供离线/地图切换/重建。
- root在同一实体Y排序位置、阴影后、主体前调用，使用与主体相同的当前位置/相机；本任务不接现有世界组件，缺效果应继续保留主体。

## 构建与实际产物

显式源/输出目录；构建器允许root以后指定正式 `web/forest-effect`，但拒绝输出与原client目录包含重叠、已有目标文件为symlink或非文件。所有源pin验证及包构建通过后才创建输出，使用临时文件加原子替换。本次只写自己var：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python \
  tools/build_forest_attached_effect.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output var/t864/assets
```

|实际产物|SHA-256|
|---|---|
|`var/t864/assets/forest-attached-assets.js`|`3b3c14d8fffe60d24b4efcf3f34da08afd20a90325a0b1566711ad11c11a58ee`|
|`var/t864/assets/ef810-pack.json`|`d8090ed2b1857d5c36773f8ffa35fadac510d61d9f450712c50257c468103e6a`|
|`var/t864/assets/manifest.json`|`f8d43b6b97232bd2c3772c933e1aa0fd2ab6db40e9203cd517696660184d068e`|

四原源SHA与 `docs/evidence/t860-forest-effect-source` 一致，manifest保留完整源pins和输出hash。独占 `var/t864/build.log`、`js-built-pack.log` 与上述产物需在里程碑清理前归档；不能只留下任务文档。

## 有限验证结果

- `PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_forest_attached_effect.py -v`：**6项通过**。六帧像素/锚点/timeline与T860逐字段一致、全部23,334条像素×7背景独立整数式比较（163,338次）、四文件逐一变字节/截断拒绝、缺源不建输出、可重现构建/hash、目录重叠及symlink保护。
- `node tests/js/test_forest_attached_effect.js`：**9组通过**，默认归档fixture；随后以实际产物参数 `var/t864/assets/forest-attached-assets.js` 再跑同9组通过。六帧两整轮、全画布独立像素oracle、四边裁切、两实例首次绘制相位、离屏retain后继续tick、移动/相机、方向/死亡无相位输入、五种身份换代、删除/clear、缺pack、画布异常、黑色混合与skip/alpha保持。
- 初次Python执行因沙箱不能在新授权隔离树创建var而失败，pixel两项已过；扩展到该任务树的文件写权限后同命令6项通过。是执行环境权限，不是产品或测试逻辑缺陷；无规则降级、未据此派生驱动。
- `git diff --check`通过；未重跑无关经济门禁或全项目检查。

## 尚未验收

root正常页接线、实体层级/主体遮挡、地图/同步清理和实际资源加载；Windows实际刷新/色深/像素对照；RGB555模式、其它effect编号、罕见复制/变形和父级隐藏路径。以上保留欠项，当前只能称固定422附着层离线实现通过，不能称森林地图视觉完整或实服已验。
