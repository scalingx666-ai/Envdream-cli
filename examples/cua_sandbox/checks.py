"""Checks for cua_sandbox: the notes file was saved via the UI and dark mode is on."""


def check_notes_saved(state):
    """/docs/notes.txt 内容为 UI 里输入的文本。"""
    return state["files"].get("/docs/notes.txt") == "Envdream CUA demo"


def check_dark_mode_on(state):
    """系统设置里的 dark_mode 已打开。"""
    return state["prefs"].get("dark_mode") is True


def check_save_clicked(state):
    """动作日志里有 editor 的 save 点击事件。"""
    return any(a.get("app") == "editor" and a.get("element") == "save" and a.get("effect") == "saved"
               for a in state.get("actions", []))


def check_toggle_clicked(state):
    """动作日志里有 settings 的 dark_toggle 点击事件。"""
    return any(a.get("app") == "settings" and a.get("element") == "dark_toggle"
               for a in state.get("actions", []))


def check_foreground_is_settings(state):
    """任务结束时前台窗口是 settings。"""
    return state.get("active_app") == "settings"
