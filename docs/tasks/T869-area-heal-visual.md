# T869 · 群体治疗12最小原表现研究

2026-12-09；共同代码基线94e7b500。状态：有限研究交付，待root审查/归档/实施；未提交、未修改公共文件。只写本任务单、`docs/research/t869-area-heal-visual.md`与`var/t869/`；无子分支/worktree、网络、实服/API/SQL、Chrome、配置凭据或共享缓存操作。

已读CURRENT、CONTRACTS顶部T862、T859/source.json/verify_source.py与T860；复用T773/T779/T750既成原路径，不重复T867四目标治疗或HP/MP验证。

交付契约见[原表现研究](../research/t869-area-heal-visual.md)。重要纠正：220/221是lv1/lv2目标脚本（ef120/ef130），中心额外脚本是**222/ef412**，不是221；源`41ae77`立即数与`0x9876a8+222*0x278`严格一致。root应纠正T859相关一句，保留历史修正说明。

资源全部可直接用现marked解码器；15/19/6帧与60825/126588/643202像素完整消费，全部<512。三资源均有溢出，必须用fireball/area-stun的OR后u16原混合，不能复用selfheal无溢出假设。目标效果1450/1850ms完成，中心pass4双timer750ms完成；原下一目标清理阶段移除。声音95逐目标创建一次；无后继槽。

可复跑：

```sh
python3 -B var/t869/reproduce.py > var/t869/source.json
```

仅只读固定本地原源、既有已归档客户端证据与工具；不读取配置，输出仅stdout。12原源文件固定SHA、25个既有窗口逐字节匹配、本次19个有限窗口及中心立即数、三套全部INA/AN结构/像素摘要和WAV长度通过。首次探索给通用decoder过大的frame cap被拒后按已有上限正确调用成功，属于研究调用参数错误，未修改产品或派生测试任务。没有跑全默认测试/经济复验；不冒充正常页或Windows表现通过。

唯一必要var：`var/t869/reproduce.py`、`var/t869/source.json`。root里程碑归档必须保存二者及本研究文件；没有额外未提交代码、缓存、原资源拷贝或隐藏产物。sha和字节数见随交付生成的`var/t869/manifest.json`，manifest本身可重建。完成后停止写入，由root继续最小表现实施。

root审查：原证已归档至docs/evidence对应t869/t870目录。归档脚本改为相对仓库根；T870依赖改为已归档T751同hash文件。root复跑T870逐字相等，T869仅归档脚本自身路径/hash元数据变化，其余全量相等。有限研究验收，非实服/Windows/持久化完成。
