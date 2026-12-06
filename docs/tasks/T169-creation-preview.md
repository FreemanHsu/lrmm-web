# T169 · 创建页完整人物静态预览

2026-12-07；共同基线 `6ba1487`；有限交付完成，待 root 主审。没有git写入、web/公共缓存修改、原资料/配置写入、HTTP/网络/SQL/实服或服务进程操作。

## 交付与证据索引

- `tools/build_character_creation_preview.py`：原四类型×三发色，双RGB555/RGB565；只写var/t169-creation-preview。
- `tests/unit/test_character_creation_preview.py`：7项无资源规则/拒绝测试；显式屏蔽PIL/decode/build_avatar后仍可导入。
- `tests/assets/test_character_creation_preview.py`：4项独立原资源验证；需Pillow与显式LRMM_CLIENT_ROOT，未提供时明确SkipTest。
- [原代码与像素证据](../research/character-creation-preview.md)：有限源链、8新增AN指纹、三层映射、锚点、颜色与Windows边界。
- `var/t169-creation-preview/character-creation-preview.json`：17源、21代码窗、12候选及27项产物指纹。
- `var/t169-creation-preview/build-report.json`：status passed，missing/mismatched/skipped/unresolved_layers均空。
- `var/t169-creation-preview/creation-preview-rgb555.png`、`creation-preview-rgb565.png`：138×380原生图集；24张分候选PNG、源words快照同时保留。

## 实际检查

```sh
.venv/bin/python -B tools/build_character_creation_preview.py \
  --client-root /Users/jun/Documents/lrmm/client-test/猎人mm客户端
/usr/bin/python3 -B -m unittest discover -s tests/unit -p test_character_creation_preview.py -v
LRMM_CLIENT_ROOT=/Users/jun/Documents/lrmm/client-test/猎人mm客户端 \
  .venv/bin/python -B -m unittest discover -s tests/assets -p test_character_creation_preview.py -v
```

实际结果：构建12候选成功；系统Python **7/7 PASS**；venv+真实资源 **4/4 PASS，无跳过**。资产测试用独立稀疏解码器重算所有源word，再逐像素叠加原1/2/4顺序；核全部24张候选图及两图集的透明、颜色与尺寸；直接读INA字段核原排序/时间轴/flags，读AN头核锚点；核所有源/产物指纹；第二目录重复构建manifest完全一致。

两套图集通过本地view_image实际目视：四类完整身体与三原始发色可见，没有缺失层或合成错位的明显迹象。此处“目视”仅生成PNG检查，**不是Windows对照或实服通过**。

本次生成证据hash：

|文件|SHA-256|
|---|---|
|character-creation-preview.json|`3dd63510f3f69ab9a7075d6496d77b1ca20d3b281a5147c68f08c6cfe4a7273d`|
|creation-preview-rgb555.png|`090de8117547aae661a8591773c243b451bced1b156c6476e67d23868cb57e17`|
|creation-preview-rgb565.png|`ba5ab2f613a70d67291a90426649f0530b672a628822cb97c54d73a1969317b6`|
|creation-preview-pixels.json|`6bf3e9c2cf9d415880c23e510d0a2898ca37057d38180be66e9188559dc7c959`|
|build-report.json|`70d6750b067d70f52d4310dc19672ef482b02daa582010e1f1878014e1ccf7f3`|

## 主审注意

原layer1是动态hb注入，其时间轴来自layer2，而原layer2文件为he。未着色body/he也必须进行原565转换，不能只切头发格式。12个head仍是tint值，不是文件索引。两模式的取舍等待Windows显示模式证据；此批不猜默认原模式，不宣称其他动作/装备、屏幕几何或保存已通过。

## root主审与构建接线
root阅读实际组合/颜色/排序实现，目视原四类×三外观完整静态图集；系统python7unit及venv原资源4项复验PASS。增加精确受限生产输出web/character-creation并接build_preview，已实际构建。当前网页按候选加载RGB565静态原图，不以此声称Windows运行显示模式/控件几何已对照。
