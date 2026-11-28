import json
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
        # Read stdin as UTF-8 bytes explicitly to avoid Windows cp936 (GBK) mojibake
        # corrupting backslash escapes in paths containing Chinese usernames.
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
