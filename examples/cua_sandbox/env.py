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
