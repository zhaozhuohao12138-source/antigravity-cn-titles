# 自动中文任务标题（auto-chinese-title）

为 Antigravity 提供全自动中文任务命名与中文运行状态输出：

1. **左侧任务名称自动中文化（`Stop` 钩子）**
   - 每轮对话结束时自动检查当前对话的左侧标题（`annotations.title`）。
   - 如果标题为空或仍为英文，钩子会提醒 Agent 调用本地 `ConversationService/UpdateConversation` 接口改为简短中文标题；已是中文或子代理对话则直接放行。
2. **运行框状态与摘要中文化（`rules/AGENTS.md` 全局规则）**
   - 在插件启用期间常驻生效，要求 Agent 在填写 `toolSummary`、`update_focus`、`update_steps` 与子代理 `Role` 时优先使用简短简体中文。
