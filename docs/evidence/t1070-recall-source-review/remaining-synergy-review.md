# T1070 剩余协同分支（独立只读检查）

原 `BattleOffHench` 并不无条件撤销所有剩余宠物的协同。`GetSynergyKey`（0x0806b570，race 读取 0x0806b5a8）以服务 `S_MONSTER[resource]` 的 race 字节和 `GetSNGStepByLevel(level)` 组成组键。`MinuseHench`（0x0806bdb0）仅删除源所在组；组空返回 1；代表槽未变返回 3；代表槽变化返回旧代表槽 + 4。

`BattleOffHench` 在 0x080ab794 对返回值 ≤1 直接结束。之后须 `GetDivideList` 成功且返回值 >3，才在 0x080ab813 将同组新代表设为 synergy=1，调用 Refresh（0x080ab821）、SetSynergyValue（0x080ab89e）、主人效果重算（0x080ab840）和 BC（0x080ab85c）。这是同组代表转移，不是遍历其它全部活动宠物；若实际触发，这个 BC 的完整 stats 仍可能重算，不能事先豁免。

固定原客户端 monster.sct（SHA256 `accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820`）第 4 零基字段：2035 异次元简 race=7；2034 异次元波伊 race=6；543 卡鲁昆 race=0。现实际仅余 active1/2035、active2/2034，若当前服务种族配置与该原表相同，两者键必不同，与 level-step 无关。删除 active1 后其组空返回 1，原分支不会给 active2 发协同 BC；两者 synergy=1 本身不表示同组。

限制：本轮禁止 DB/实服，因此未直接读取当前服务 S_MONSTER 或其配置。这是原函数与原客户端配置的条件性结论，不能声称当前服务配置已核验，也不能证明所有历史组状态无异常。若后续实际出现非源 stats/synergy 改变，保持当前停止门，保留原包另行核验，不判为已解释、也不直接误报产品缺陷。没有执行剩余召回。

`remaining-synergy-review.py/json` 保留原三输入 SHA、4 个原字节/反汇编窗口及完整三条原表记录；原 T1070 source-review/review 文件未改。
