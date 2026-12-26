# 参考示例：cua_sandbox

## env.json

```json
{
  "env_id": "tiny_desktop",
  "method_id": "cua_sandbox",
  "topic": "迷你桌面沙箱：编辑器保存文件 + 设置开关",
  "description": "桌面状态机：open_app/type_text/click/snapshot；前台窗口约束与元素校验，动作写入日志。",
  "class_name": "Env",
  "tools": [
    "click",
    "open_app",
    "snapshot",
    "type_text"
  ],
  "state_keys": [
    "actions",
    "active_app",
    "apps",
    "buffer",
    "files",
    "prefs"
  ],
  "provenance": [
    {
      "name": "awesome-environment (桌面/OS 沙箱环境)",
      "url": "https://github.com/scalingx666-ai/awesome-environment"
    },
    {
      "name": "OSWorld-MCP",
      "url": "https://arxiv.org/abs/2510.24563"
    },
    {
      "name": "Gym-Anything: Turn any Software into an Agent Environment",
      "url": "https://arxiv.org/abs/2604.06126"
    },
    {
      "name": "Windows Agent Arena",
      "url": "https://arxiv.org/abs/2409.08264"
    },
    {
      "name": "macOSWorld",
      "url": "https://arxiv.org/abs/2506.04135"
    }
  ]
}
```

## scenario.json

```json
{
  "task": "在桌面环境里：打开编辑器，把文本 “Envdream CUA demo” 输入到文档输入框，点击保存把内容写入 /docs/notes.txt；然后打开系统设置，点击暗色模式开关把它打开。结束时前台应停在设置窗口。",
  "initial_state": {
    "apps": {
      "editor": {
        "open": false
      },
      "settings": {
        "open": false
      }
    },
    "active_app": null,
    "buffer": "",
    "files": {
      "/docs/notes.txt": ""
    },
    "prefs": {
      "dark_mode": false
    },
    "actions": []
  }
}
```

## solution.json

```json
[
  {
    "tool": "open_app",
    "args": {
      "app": "editor"
    }
  },
  {
    "tool": "type_text",
    "args": {
      "element_id": "txt",
      "text": "Envdream CUA demo"
    }
  },
  {
    "tool": "click",
    "args": {
      "element_id": "save"
    }
  },
  {
    "tool": "open_app",
    "args": {
      "app": "settings"
    }
  },
  {
    "tool": "click",
    "args": {
      "element_id": "dark_toggle"
    }
  }
]
```

## env.py

```python
"""cua_sandbox example: a tiny deterministic desktop (two apps, one text field, one toggle).

State: apps.open, active_app, editor buffer, files, prefs, actions log.
Tools: open_app(app), type_text(element_id, text), click(element_id), snapshot().
Acting on a closed app or unknown element raises ValueError.
"""
import copy

DEFAULT_ELEMENTS = {
    "editor": [
        {"id": "txt", "role": "textfield", "label": "document"},
        {"id": "save", "role": "button", "label": "save to /docs/notes.txt"},
    ],
    "settings": [
        {"id": "dark_toggle", "role": "switch", "label": "dark mode"},
    ],
}


class Env:
    def __init__(self, state=None):
        if state is None:
            self.state = {"apps": {"editor": {"open": False}, "settings": {"open": False}},
                          "active_app": None, "buffer": "", "files": {"/docs/notes.txt": ""},
                          "prefs": {"dark_mode": False}, "actions": []}
        else:
            self.state = copy.deepcopy(state)
            self.state.setdefault("apps", {"editor": {"open": False}, "settings": {"open": False}})
            self.state.setdefault("active_app", None)
            self.state.setdefault("buffer", "")
            self.state.setdefault("files", {"/docs/notes.txt": ""})
            self.state.setdefault("prefs", {"dark_mode": False})
            self.state.setdefault("actions", [])

    def get_state(self):
        """Return a deep copy of the desktop state."""
        return copy.deepcopy(self.state)

    def _active(self):
        app = self.state["active_app"]
        if app is None:
            raise ValueError("no active app; call open_app first")
        return app

    def open_app(self, app):
        """Bring an application window to the foreground."""
        if app not in self.state["apps"]:
            raise ValueError("unknown app: %s" % app)
        self.state["apps"][app]["open"] = True
        self.state["active_app"] = app
        self.state["actions"].append({"op": "open_app", "app": app})
        return {"active_app": app}

    def snapshot(self):
        """Return what is on screen: active app, its elements, buffer and prefs."""
        app = self.state["active_app"]
        elements = copy.deepcopy(DEFAULT_ELEMENTS.get(app, [])) if app else []
        return {"active_app": app, "elements": elements, "buffer": self.state["buffer"],
                "prefs": copy.deepcopy(self.state["prefs"])}

    def type_text(self, element_id, text):
        """Type text into a textfield of the foreground app."""
        app = self._active()
        ids = [e["id"] for e in DEFAULT_ELEMENTS.get(app, [])]
        if element_id not in ids:
            raise ValueError("element %s not in %s" % (element_id, app))
        if element_id != "txt":
            raise ValueError("element %s is not a textfield" % element_id)
        self.state["buffer"] = text
        self.state["actions"].append({"op": "type_text", "app": app, "element": element_id, "chars": len(text)})
        return {"buffer": self.state["buffer"]}

    def click(self, element_id):
        """Click an element of the foreground app (save button or dark-mode switch)."""
        app = self._active()
        ids = [e["id"] for e in DEFAULT_ELEMENTS.get(app, [])]
        if element_id not in ids:
            raise ValueError("element %s not in %s" % (element_id, app))
        if app == "editor" and element_id == "save":
            if not self.state["buffer"]:
                raise ValueError("nothing to save: the editor buffer is empty")
            self.state["files"]["/docs/notes.txt"] = self.state["buffer"]
            self.state["actions"].append({"op": "click", "app": app, "element": element_id, "effect": "saved"})
            return {"saved": "/docs/notes.txt", "bytes": len(self.state["buffer"])}
        if app == "settings" and element_id == "dark_toggle":
            self.state["prefs"]["dark_mode"] = not self.state["prefs"]["dark_mode"]
            self.state["actions"].append({"op": "click", "app": app, "element": element_id,
                                          "effect": "dark_mode=%s" % self.state["prefs"]["dark_mode"]})
            return {"dark_mode": self.state["prefs"]["dark_mode"]}
        raise ValueError("element %s has no click handler" % element_id)
```

## checks.py

```python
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
```

