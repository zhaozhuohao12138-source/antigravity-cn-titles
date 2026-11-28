import json
import os
import shutil
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

VERSION = "1.2.0"
RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
TARGET_DIR = Path.home() / ".gemini" / "config" / "plugins" / "auto-chinese-title"
PRISM_CONFIG = Path.home() / ".gemini" / "config" / "plugins" / "obsidian-prism" / "config.json"
CACHE_FILE = Path(tempfile.gettempdir()) / "auto_chinese_title_seen.json"


def has_python():
    return shutil.which("python") is not None


def detect_installed_version():
    pj = TARGET_DIR / "plugin.json"
    if not pj.is_file():
        return None
    try:
        data = json.loads(pj.read_text(encoding="utf-8"))
        return str(data.get("version") or "未知版本")
    except Exception:
        return "未知版本"


def detect_hook_engine():
    hj = TARGET_DIR / "hooks.json"
    if hj.is_file():
        try:
            txt = hj.read_text(encoding="utf-8")
            if "check_title.ps1" in txt:
                return "PowerShell 免环境模式"
            if "check_title.py" in txt:
                return "Python 模式"
        except Exception:
            pass
    return "Python 优先（自动）" if has_python() else "PowerShell 兜底（自动）"


def detect_prism_thought_status():
    if not PRISM_CONFIG.is_file():
        return "未安装 Obsidian Prism"
    try:
        cfg = json.loads(PRISM_CONFIG.read_text(encoding="utf-8"))
        mode = str(cfg.get("thoughtTranslate") or "off").strip().lower()
        if mode in ("machine", "ai"):
            return f"已开启（{mode}）"
        return "未开启（off）"
    except Exception:
        return "状态未知"


def build_hooks_json(use_python):
    cmd = (
        "python check_title.py"
        if use_python
        else "powershell -NoProfile -ExecutionPolicy Bypass -File check_title.ps1"
    )
    payload = {
        "auto-chinese-title": {
            "Stop": [
                {
                    "type": "command",
                    "command": cmd,
                    "timeout": 10,
                }
            ]
        }
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def copy_resource(rel_path, dst_path):
    src = RESOURCE_ROOT / rel_path
    if not src.is_file():
        raise FileNotFoundError(f"缺少安装资源文件：{src}")
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst_path)


def main():
    root = tk.Tk()
    root.title(f"Antigravity 自动中文插件安装器 v{VERSION}")
    root.geometry("460x305")
    root.resizable(False, False)

    ico_path = RESOURCE_ROOT / "assets" / "app.ico"
    if ico_path.is_file():
        try:
            root.iconbitmap(default=str(ico_path))
        except Exception:
            pass

    status_plugin_var = tk.StringVar()
    status_engine_var = tk.StringVar()
    status_prism_var = tk.StringVar()

    def refresh_status():
        ver = detect_installed_version()
        if ver is None:
            status_plugin_var.set("插件状态：未安装")
        elif ver == VERSION:
            status_plugin_var.set(f"插件状态：已安装（最新 v{ver}）")
        else:
            status_plugin_var.set(f"插件状态：已安装旧版 v{ver}（可点击下方更新至 v{VERSION}）")

        py_ok = "已检测到 python" if has_python() else "未检测到 python，自动启用 PowerShell 兜底"
        status_engine_var.set(f"运行引擎：{detect_hook_engine()}（{py_ok}）")
        status_prism_var.set(f"思考转译联动：{detect_prism_thought_status()}")

    def do_install():
        try:
            use_py = has_python()
            copy_resource("plugin.json", TARGET_DIR / "plugin.json")
            copy_resource("check_title.py", TARGET_DIR / "check_title.py")
            copy_resource("check_title.ps1", TARGET_DIR / "check_title.ps1")
            copy_resource(Path("rules") / "AGENTS.md", TARGET_DIR / "rules" / "AGENTS.md")
            copy_resource(Path("assets") / "logo.svg", TARGET_DIR / "assets" / "logo.svg")
            (TARGET_DIR / "hooks.json").write_text(build_hooks_json(use_py), encoding="utf-8")
            refresh_status()
            engine_desc = "Python（check_title.py）" if use_py else "PowerShell 免环境兜底（check_title.ps1）"
            messagebox.showinfo(
                "安装 / 更新成功",
                f"插件 v{VERSION} 已安装到：\n{TARGET_DIR}\n\n当前引擎：{engine_desc}\n新开对话即可自动生效。",
            )
        except Exception as e:
            messagebox.showerror("安装失败", str(e))

    def do_uninstall():
        try:
            if TARGET_DIR.exists():
                shutil.rmtree(TARGET_DIR)
                refresh_status()
                messagebox.showinfo("卸载成功", f"已移除插件目录：\n{TARGET_DIR}")
            else:
                refresh_status()
                messagebox.showinfo("提示", "当前未安装该插件，无需卸载。")
        except Exception as e:
            messagebox.showerror("卸载失败", str(e))

    def do_open_dir():
        target = TARGET_DIR if TARGET_DIR.exists() else TARGET_DIR.parent
        target.mkdir(parents=True, exist_ok=True)
        os.startfile(str(target))

    def do_reset_cache():
        try:
            if CACHE_FILE.is_file():
                CACHE_FILE.unlink()
                messagebox.showinfo("已重置", "已清空标题检测去重缓存。")
            else:
                messagebox.showinfo("提示", "当前没有待清理的缓存文件。")
        except Exception as e:
            messagebox.showerror("清理失败", str(e))

    tk.Label(
        root,
        text="Antigravity 自动中文任务标题 & 运行状态插件",
        font=("Microsoft YaHei UI", 11, "bold"),
        pady=12,
    ).pack()

    status_frame = tk.LabelFrame(root, text=" 当前环境与状态检测 ", font=("Microsoft YaHei UI", 9), padx=12, pady=8)
    status_frame.pack(fill="x", padx=20, pady=(0, 12))

    for var in (status_plugin_var, status_engine_var, status_prism_var):
        tk.Label(
            status_frame,
            textvariable=var,
            font=("Microsoft YaHei UI", 8),
            anchor="w",
            justify="left",
        ).pack(fill="x", pady=2)

    btn_frame = tk.Frame(root)
    btn_frame.pack(pady=6)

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

    sub_frame = tk.Frame(root)
    sub_frame.pack(pady=(6, 10))

    tk.Button(
        sub_frame,
        text="打开插件目录",
        command=do_open_dir,
        width=14,
        font=("Microsoft YaHei UI", 8),
    ).pack(side=tk.LEFT, padx=8)

    tk.Button(
        sub_frame,
        text="重置检测缓存",
        command=do_reset_cache,
        width=14,
        font=("Microsoft YaHei UI", 8),
    ).pack(side=tk.LEFT, padx=8)

    refresh_status()
    root.mainloop()


if __name__ == "__main__":
    main()
