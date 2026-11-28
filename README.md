# 自动中文任务标题（auto-chinese-title）

为 Antigravity 提供全自动中文任务命名与中文运行状态输出：

1. **左侧任务名称自动中文化（`Stop` 钩子）**
   - 每轮对话结束时自动检查当前对话的左侧标题（`annotations.title`）。
   - 如果标题为空或仍为英文，钩子会提醒 Agent 调用本地 `ConversationService/UpdateConversation` 接口改为简短中文标题；已是中文或子代理对话则直接放行。
2. **运行框状态与摘要中文化（`rules/AGENTS.md` 全局规则）**
   - 在插件启用期间常驻生效，要求 Agent 在填写 `toolSummary`、`update_focus`、`update_steps` 与子代理 `Role` 时优先使用简短简体中文。
# Antigravity 自动中文化插件（auto-chinese-title）

让 Antigravity 桌面端的左侧任务标题与运行状态自动变成简体中文。

## 功能说明
1. **左侧任务名称自动改中文**（`Stop` 钩子 + `check_title.py`）
   - 每轮对话结束后自动检查当前任务标题；若为空或纯英文，则提示 Agent 自动改为简短中文标题。
2. **运行框摘要与步骤默认中文**（`rules/AGENTS.md`）
   - 约束 Agent 在填写命令摘要、实时焦点状态、步骤清单和子代理角色时一律使用简体中文。
3. **思考正文中文显示（联动说明）**
   - 若希望折叠栏内的「思考过程（Thought）」正文也实时译成中文，需配合安装 **Obsidian Prism** 插件并开启其思考转译功能（`thoughtTranslate`）。

## 安装方法
### 方法一：Git 命令安装
- **Windows（PowerShell）**：
  ```powershell
  git clone https://github.com/zhaozhuohao12138-source/antigravity-auto-chinese.git "$env:USERPROFILE\.gemini\config\plugins\auto-chinese-title"
  ```
- **macOS / Linux**：
  ```bash
  git clone https://github.com/zhaozhuohao12138-source/antigravity-auto-chinese.git ~/.gemini/config/plugins/auto-chinese-title
  ```

### 方法二：手动下载安装
1. 点击仓库右上角绿色 **`Code`** → **`Download ZIP`** 并解压。
2. 将文件夹改名为 `auto-chinese-title`，放入 `用户目录/.gemini/config/plugins/` 下。

## 使用前提与管理
- 本机需已安装 Python（macOS / Linux 若终端只有 `python3`，请把 `hooks.json` 中的 `python` 改为 `python3`）。
- 放好后重启或新开对话即可自动生效，也可在 Antigravity 插件设置中随时关闭或卸载。
