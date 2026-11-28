import json
import os
import shutil
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

TARGET_DIR = Path.home() / ".gemini" / "config" / "plugins" / "auto-chinese-title"

PLUGIN_JSON = """{
  "name": "auto-chinese-title",
  "displayName": "自动中文任务标题",
  "description": "Automatically ensures sidebar conversation titles and agent running-status summaries/steps are written in concise Chinese.",
  "version": "1.1.0"
}
"""

HOOKS_JSON = """{
  "auto-chinese-title": {
    "Stop": [
      {
        "type": "command",
        "command": "python check_title.py",
        "timeout": 10
      }
    ]
  }
}
"""

AGENTS_MD = """# 中文界面与运行状态输出规范

当用户使用中文交流时，除代码中必须保留的标识符、路径或专有名词外，调用以下工具参数请**一律使用简短自然的简体中文**（不要使用英文短句）：

- `run_command` 的 `toolSummary`：用 2~8 个汉字概括命令目的（例如：`检查系统状态`、`运行测试脚本`、`查找桌面文件`）。
- `update_focus` 的 `focus`：用简短中文动宾短语描述当前阶段目标（例如：`正在检查配置状态`、`正在修改插件规则`）。
- `update_steps` 的每个步骤 `title`：用简短中文祈使短语命名（例如：`检查本地配置`、`添加全局中文规则`、`验证生效结果`）。
- `invoke_subagent` 的 `Role`：使用简短中文角色名（例如：`代码调研助手`、`壁纸生成助手`）。
- 若需设置对话标题（`ConversationService/UpdateConversation`），使用 4~12 个汉字概括主题。
"""

CHECK_TITLE_PY = r'''import json
import os
import re
import sys
import tempfile
import urllib.request

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
STATE_FILE = os.path.join(tempfile.gettempdir(), "auto_chinese_title_seen.json")
MAX_STATE_ENTRIES = 200


def emit(obj):
    data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()


def has_chinese(text):
    return bool(text and CJK_RE.search(text))


def get_conversation_via_api(cid):
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip()
    token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip()
    if not addr or not token:
        return None
    req = urllib.request.Request(
        f"http://{addr}/product.v1.ConversationService/GetConversation",
        data=json.dumps({"conversationId": cid}).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": token,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=2) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_pbtxt_path(cid):
    return os.path.join(
        os.path.expanduser("~"), ".gemini", "antigravity", "annotations", f"{cid}.pbtxt"
    )


def get_title_from_pbtxt(cid):
    pbtxt_path = get_pbtxt_path(cid)
    if not os.path.isfile(pbtxt_path):
        return ""
    with open(pbtxt_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    m = re.search(r'title\s*:\s*"((?:\\.|[^"\\])*)"', content)
    if not m:
        return ""
    raw = m.group(1)
    if "\\" in raw:
        try:
            raw_bytes = raw.encode("latin-1").decode("unicode_escape").encode("latin-1")
            return raw_bytes.decode("utf-8", errors="replace")
        except Exception:
            pass
    return raw


def is_user_conversation_local(cid, payload):
    if (payload.get("lastUserInput") or "").strip():
        return True
    if os.path.isfile(get_pbtxt_path(cid)):
        return True
    tp = (payload.get("transcriptPath") or "").strip()
    if tp and os.path.isfile(tp):
        try:
            with open(tp, "r", encoding="utf-8", errors="replace") as f:
                first_line = f.readline()
            if '"USER_EXPLICIT"' in first_line:
                return True
        except Exception:
            pass
    return False


def already_prompted(cid, title):
    try:
        if os.path.isfile(STATE_FILE):
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {}
    except Exception:
        data = {}

    if data.get(cid) == title:
        return True

    data[cid] = title
    if len(data) > MAX_STATE_ENTRIES:
        keys = list(data.keys())[-MAX_STATE_ENTRIES:]
        data = {k: data[k] for k in keys}
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception:
        pass
    return False


def main():
    try:
        raw_input = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        payload = json.loads(raw_input) if raw_input.strip() else {}
    except Exception:
        emit({})
        return

    if payload.get("continuationActive"):
        emit({})
        return

    if payload.get("terminationReason") != "NO_TOOL_CALL":
        emit({})
        return

    cid = (payload.get("conversationId") or "").strip()
    if not cid:
        emit({})
        return

    title = ""
    try:
        conv = get_conversation_via_api(cid)
        if conv is not None:
            meta = conv.get("metadata") or {}
            if meta.get("parentConversationId"):
                emit({})
                return
            title = (conv.get("annotations") or {}).get("title") or ""
        else:
            if not is_user_conversation_local(cid, payload):
                emit({})
                return
            title = get_title_from_pbtxt(cid)
    except Exception:
        try:
            if not is_user_conversation_local(cid, payload):
                emit({})
                return
            title = get_title_from_pbtxt(cid)
        except Exception:
            emit({})
            return

    if has_chinese(title):
        emit({})
        return

    if already_prompted(cid, title):
        emit({})
        return

    reason = (
        "当前对话的左侧任务标题（annotations.title）尚未设置为中文"
        f"（当前值为 {title!r}）。请立即调用本地 ConversationService/UpdateConversation 接口"
        "（参考 conversations skill，使用环境变量 ANTIGRAVITY_LS_ADDRESS、ANTIGRAVITY_CSRF_TOKEN "
        "和 ANTIGRAVITY_CONVERSATION_ID），将 annotations.title 更新为 4~12 个汉字的简短中文任务名称"
        "（概括本次对话主题）。更新完成后无需向用户解释标题修改过程，直接结束本轮即可。"
    )
    emit({"decision": "continue", "reason": reason})


if __name__ == "__main__":
    main()
'''


def has_python():
    return shutil.which("python") is not None


def do_install():
    try:
        (TARGET_DIR / "rules").mkdir(parents=True, exist_ok=True)
        (TARGET_DIR / "plugin.json").write_text(PLUGIN_JSON, encoding="utf-8")
        (TARGET_DIR / "hooks.json").write_text(HOOKS_JSON, encoding="utf-8")
        (TARGET_DIR / "check_title.py").write_text(CHECK_TITLE_PY, encoding="utf-8")
        (TARGET_DIR / "rules" / "AGENTS.md").write_text(AGENTS_MD, encoding="utf-8")
        tip = "" if has_python() else "\n\n注意：未检测到 python 命令，左侧自动改名需要本机安装 Python。"
        messagebox.showinfo("安装成功", f"插件已安装到：\n{TARGET_DIR}\n\n新开对话即可自动生效。{tip}")
    except Exception as e:
        messagebox.showerror("安装失败", str(e))


def do_uninstall():
    try:
        if TARGET_DIR.exists():
            shutil.rmtree(TARGET_DIR)
            messagebox.showinfo("卸载成功", f"已移除插件目录：\n{TARGET_DIR}")
        else:
            messagebox.showinfo("提示", "当前未安装该插件，无需卸载。")
    except Exception as e:
        messagebox.showerror("卸载失败", str(e))


def main():
    root = tk.Tk()
    root.title("Antigravity 自动中文插件安装器 v1.1.0")
    root.geometry("420x210")
    root.resizable(False, False)

    tk.Label(
        root,
        text="Antigravity 自动中文任务标题 & 运行状态插件",
        font=("Microsoft YaHei UI", 11, "bold"),
        pady=14,
    ).pack()

    tk.Label(
        root,
        text=f"安装路径：{TARGET_DIR}",
        font=("Microsoft YaHei UI", 8),
        fg="#555555",
        wraplength=390,
    ).pack(pady=(0, 14))

    btn_frame = tk.Frame(root)
    btn_frame.pack(pady=8)

    tk.Button(
        btn_frame,
        text="一键安装 / 更新",
        command=do_install,
        width=16,
        height=2,
        bg="#2563eb",
        fg="white",
        font=("Microsoft YaHei UI", 9, "bold"),
    ).pack(side=tk.LEFT, padx=10)

    tk.Button(
        btn_frame,
        text="一键卸载",
        command=do_uninstall,
        width=14,
        height=2,
        font=("Microsoft YaHei UI", 9),
    ).pack(side=tk.LEFT, padx=10)

    root.mainloop()


if __name__ == "__main__":
    main()
