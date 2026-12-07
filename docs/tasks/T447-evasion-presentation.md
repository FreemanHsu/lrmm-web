# T447 回避术自用表现资源

基线 `a8b3bc4`，分支 `codex/t447-evasion-presentation`。限定 skill1/lv1→self；只读原 client EXE/SCT/INA/AN/WAV，未连接网络、实服、SQL或执行原 Windows 客户端。根 agent 追加授权独立 `tools/evasion_effect.py`，其余旧 decoder、主 cache、web、游戏状态均未修改。

## 可接入交付

`skillinfo` 第一行 lv1→100，原 `spl100` 的单一启用效果槽映射 `ef413/action0`、target 附着、draw pass1、offset(0,0)、阈值2、stationary0、音效88。匹配本人当前连接的成功99（skill1/lv1/result1，固定自用）走 `41ac7c` unsigned skill-2 比较的默认分支，`41aee7` 创建一次效果，随后角色 action3。self位置差0使方向0。type0沿用当前装备层合成动作，20步交替50/25ms、750ms；不替换裸角色贴图。

原特效21步为 frame0..20，不是治愈术的42步。frame0原锚点(-400,-300)、0×0、零记录，是有效空帧，必须保留INA步骤且跳过绘图。其余20帧可见包络 `[-69,-29,69,62]`，166439个稀疏像素。25ms逻辑tick、每2tick推进，step到20立刻重置0并标记完成，下一tick删除：1000ms完成、1025ms清理，名义完整数组1050ms。正常固定分支最后可见为frame19；frame20保留在包内但不会在正常推进中被绘制，不能为了显示它延长原效果。不要给它添加额外y85或循环至3秒。

音效为原 `data/effect/0088.wav` 一次，22050Hz、双声道、16位、30749采样帧。原音效载入器按槽编号格式化文件名；`Sound.sct` 的行 `88→100` 不应错误改作0100.wav。沿用现有声音开关、音量、上下文失效及异步play清理机制。

`var/t447-evasion/assets/evasion-assets.js` 导出 `window.LRMM_EVASION`/CommonJS，包含完整原帧、actor、sound、timing、source SHA及边界。`0088.wav` 是原字节。builder只接受当前checkout `var/t447-evasion` 下输出；root后续归档并接manifest/render，不能让本builder写生产web。

## 必要的新像素规则

原ef413有17411个像素在高亮背景发生通道溢出；这些像素均为keep30/sourceRGB55532。现有selfheal非溢出profile会正确拒绝，不能放宽旧profile。新profile为 `evasion1-ef413-rgb565-or-v1`。`454d40` 将原RGB555颜色转换为RGB565贡献；`4561b0–456274` 使用8位通道加法、移位和OR，最终 `mov word`，没有饱和分支。通道和最大62，不触发8位回绕，但可能跨5位通道；最终16位写回必须保留。

```text
r = sourceR5 + floor(destR5 * keep / 30)
g = sourceG5 + floor(destG5 * keep / 30)
b = sourceB5 + floor(destB5 * keep / 30)
out565 = ((r << 11) | (g << 6) | b) & 0xffff
```

不要把各通道先 `&31`、clamp到31或转alpha。原frame1的像素(49,0)位于AN绝对offset42，`keep30/source32`：背景0x07e0→0x0800（绿进位到红）；0xffff→0xf81f；0x0020→0x0040。skip仍是不写，keep30仍可能写。独立oracle逐条转写原IMUL高32位、SAR、低8位ADD、MOVZX、OR及u16 store；全部原source/keep组合用8种背景比较，实际溢出组合对全部65536背景比较。此为离线算术对照，不声称执行原x86。

## 45状态与额外数字入口

复用T441生命周期证据。45本人开始/结束直接写effect槽与skill flag，没有在该入口创建ef413或发声音；66恢复也不能重播施法。原状态栏 `46d770` 按slot active取skill，绘制 type7/action1/frame(skill-1)，skill1为frame0。此处交付原图索引映射，未导出整个原UI或声称枚举所有skill flag读取者。root可保留权威状态显示；不能凭动画结束清除3秒效果，也不能根据旧snapshot重新播放一次性动作/音效。

`spl100 +27=1` 与治愈术不同，会进入 `41a690` 数字对象构造。固定result1/value0：对象result=1、数值两字段0，`4355be–4355ce`跳过受击状态，`435654–43578d`置完成，不进入可绘数字/非数字状态。因此本交付无数字、无受击姿态。真实99 value仍需root确认；如果非零则不能假称数字表现已经完整，需要沿该已定位入口补数值表现，不能把value当MP/HP更改。99、权威MP、45确认逻辑仍由原会话负责。

## 可复现与验收

```sh
python3 -B tools/build_evasion_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output-dir var/t447-evasion/assets
python3 -B tools/research_evasion_presentation.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
python3 -B -m unittest discover -s tests/assets -p test_evasion_assets.py -v
```

生成目录（供root在清理前归档）：`/Users/jun/.codex/worktrees/t447/lrmm-web/var/t447-evasion/assets`。

- `evasion-assets.js` SHA256 `8d768d4b2eeb87568fe168e7db8ce3815fea30bddbf74f8c4b335a86059e44d0`
- `0088.wav` SHA256 `076a03932244b78d123afdbcc84b1e45890dc8fd2ef3cb9a01005037e1232f93`

定向6项测试通过；完整源SHA、原机器码窗口、所有逐帧hash及资源映射通过full-source复验。测试首轮一项将合法像素修改误列为畸形，改为超界keep31后通过；没有为了通过测试放宽decoder。生成字节hash固定，所有必要原窗口/源SHA/逐帧锚点和像素摘要/溢出样本在 `docs/evidence/t447-evasion-presentation.json` 入库。实际浏览器显示、原Windows逐帧比较、音频延迟、实服施放/移动打断/恢复均未验证，归root接入里程碑；RGB555显示模式和其他角色类型/技能/等级不在本交付。

里程碑集成验收后root统一确认补丁等价、停止使用、无未保存成果，并先归档上述var原字节及复现材料，再清理任务worktree/临时分支；不删活跃任务或用户分支、不改变main推进方式。本分支提交交付后停止写入。
