# Antigravity 自动中文化插件（auto-chinese-title）

让 Antigravity 桌面端的左侧任务标题与运行状态自动变成简体中文，Windows 端支持**免 Python 零依赖**开箱即用。

## 效果展示

### 1. 左侧任务栏效果对比（示例）
![左侧任务栏效果对比](./assets/sidebar-comparison.png)

### 2. 运行框状态与工具摘要对比
| 启用前（默认英文思考与运行提示） | 启用后（中文状态与工具摘要） |
| --- | --- |
| ![启用前](./assets/running-before.png) | ![启用后](./assets/running-after.png) |

### 3. Windows 图形化一键安装器（v1.2.0）
![一键安装器界面](./assets/installer-ui.png)

## 功能说明
1. **左侧任务名称自动改中文**（`Stop` 钩子 + `check_title.py` / `check_title.ps1`）
   - 每轮对话结束后自动检查当前任务标题；若为空或纯英文，则提示 Agent 自动改为简短中文标题。
   - 安装器会自动检测 Python 环境：有 Python 优先运行 `check_title.py`，**未安装 Python 时自动切换系统自带的 `check_title.ps1` 兜底**。
2. **运行框摘要与步骤默认中文**（`rules/AGENTS.md`）
   - 约束 Agent 在填写命令摘要、实时焦点状态、步骤清单和子代理角色时一律使用简体中文。
3. **思考正文中文显示（联动说明）**
   - 若希望折叠栏内的「思考过程（Thought）」正文也实时译成中文，需配合安装 **[Obsidian Prism](https://github.com/RMvdesi/obsidian-prism)** 插件并开启其思考转译功能（`thoughtTranslate`）。

## 安装方法
### 方法一：Windows 一键安装包（推荐，免环境零依赖）
1. 前往右侧 **[Releases（发行版）](https://github.com/zhaozhuohao12138-source/antigravity-auto-chinese/releases)** 下载最新版 `Antigravity-Auto-Chinese-Installer.exe`。
2. 双击运行后可查看当前安装状态、运行引擎与思考转译联动状态，点击 **「一键安装 / 更新」** 即可（支持在同一界面随时 **「一键卸载」**、打开插件目录或重置检测缓存）。
3. **安全提示说明**：因开源打包的 `.exe` 未购买商业数字签名，首次运行若弹出 Windows 蓝色安全提示（SmartScreen“Windows 已保护你的电脑”），点击 **「更多信息 → 仍要运行」** 即可；安装器源码已在 [installer.py](./installer.py) 完整公开，可自行审查或重新打包。

### 方法二：Git 命令安装
- **Windows（PowerShell）**：
  ```powershell
  git clone https://github.com/zhaozhuohao12138-source/antigravity-auto-chinese.git "$env:USERPROFILE\.gemini\config\plugins\auto-chinese-title"
  ```
- **macOS / Linux**：
  ```bash
  git clone https://github.com/zhaozhuohao12138-source/antigravity-auto-chinese.git ~/.gemini/config/plugins/auto-chinese-title
  ```

### 方法三：手动下载安装
1. 点击仓库右上角绿色 **`Code`** → **`Download ZIP`** 并解压。
2. 将文件夹改名为 `auto-chinese-title`，放入 `用户目录/.gemini/config/plugins/` 下。

## 使用前提与管理
- **Windows**：通过一键 `.exe` 安装可实现零依赖运行（无 Python 时自动使用 PowerShell 兜底脚本）。
- **macOS / Linux**：需本机已安装 Python（若终端只有 `python3`，请把 `hooks.json` 中的 `python` 改为 `python3`）。
- 放好后重启或新开对话即可自动生效，也可在 Antigravity 插件设置中随时关闭或卸载。
