# T1438 W1外壳有限只读接口复核

当前草稿未发现本范围确定阻断。仅AST/文本及T1411已有build控制流阅读，未import/run/prepare/execute外壳，未访问现场。

- cfg reanchor_three_active/start_slot3/business0；旧build的summon额度0，子类另外只允许login/select/cancel/logout。独立run未调用旧run_steps，也没有summon/recall动作。
- 正常鉴权后fresh_complete、clock_start/fresh_clock与historical_fresh接口一致。初始完整state保存后调用历史桥，再read-only check_assets，before_normal_close再核；最后截图引发的真实自然尾由seal_w1独立处理，不造完整末快照。
- status observed_reanchor_requires_root_review与helper一致。finally中先正常x.close，再取真实clock_end/observed_end_utc，保留report；原raw有界读取并写SHA，最后完整source稳定检查再次保存，异常status不会被正常覆盖。
- source集合包含helper/pins、旧资产/时间/分析依赖、真实历史固定材料。候选自身pins.json还须纳入最终root sources；当前已有。未知pins尚未生成属于执行前件，不能当实现失败。
- Parent复用原自动恢复cleanup-only与close首次发现恢复时有限wait，不重造认证或关闭栈；本项未重复认证实现独审。自动恢复导致errors/新entry时seal_w1拒绝新基线，不能借正常cleanup宣称样本就绪。

执行前仍由root核：最新873完整offline/last_close和各lease released、产品/网关/HTTP来源、全部pins/sourceSHA、没有中途slot0会话、单执行者，以及prepare/execute时间/一次性目录。seal_w1不能替代这些现场前件。root W1真实report退出后还需调用seal_w1并独立根审/归档/释放，之后才能开始A；此草稿不自动启动native，符合边界。

本复核9项静态接口检查通过；具体当前wrapper SHA在root-review-checks.json。只写var/t1436，不修改root外壳或公共合同。新T1438“真实BD自然门”与旧分析器67即可门的差异，已由候选recall_boundary追加严格MP BD条件，旧分析器保持不变；无门不给回收许可。
