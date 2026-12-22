"""Per-device Breezy profiles.

Profiles are intentionally small JSON files so they are portable and easy to
back up.  The first configuration seen for a device becomes its profile; later
connections restore it automatically.
"""
import json
import os
import shutil
from pathlib import Path

from .files import get_config_dir


PROFILE_KEYS = (
    "display-distance", "display-size", "follow-threshold", "curved-display",
    "disable-physical-displays", "headset-as-primary",
    "headset-display-as-viewport-center", "remove-virtual-displays-on-disable",
    "use-optimal-monitor-config", "use-highest-refresh-rate", "monitor-spacing",
    "viewport-offset-x", "viewport-offset-y", "monitor-wrapping-scheme",
)


class ProfileManager:
    def __init__(self, settings, config_manager):
        self.settings = settings
        self.config_manager = config_manager
        self.directory = Path(get_config_dir()) / "breezydesktop" / "profiles"
        self.directory.mkdir(parents=True, exist_ok=True)

    def _path(self, device_name):
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in device_name)
        return self.directory / f"{safe}.json"

    def _values(self):
        values = {}
        for key in PROFILE_KEYS:
            value = self.settings.get_value(key)
            values[key] = value.unpack() if hasattr(value, "unpack") else value
        values["driver"] = dict(self.config_manager.config)
        return values

    def _monitor_path(self):
        return Path(get_config_dir()) / "monitors.xml"

    def restore_or_create(self, device_name):
        path = self._path(device_name)
        if not path.exists():
            self.save(device_name)
            return False
        data = json.loads(path.read_text())
        for key in PROFILE_KEYS:
            if key not in data:
                continue
            value = data[key]
            if isinstance(value, bool): self.settings.set_boolean(key, value)
            elif isinstance(value, int): self.settings.set_int(key, value)
            elif isinstance(value, float): self.settings.set_double(key, value)
            elif isinstance(value, str): self.settings.set_string(key, value)
        if isinstance(data.get("driver"), dict):
            self.config_manager.config = data["driver"]
            self.config_manager.ipc.write_config(self.config_manager.config)
        monitor_backup = path.with_suffix(".monitors.xml")
        if monitor_backup.exists() and self._monitor_path().parent.exists():
            shutil.copy2(monitor_backup, self._monitor_path())
        return True

    def save(self, device_name):
        if device_name:
            path = self._path(device_name)
            self._path(device_name).write_text(
                json.dumps(self._values(), indent=2, sort_keys=True) + "\n"
            )
            monitor_file = self._monitor_path()
            if monitor_file.exists() and not path.with_suffix(".monitors.xml").exists():
                shutil.copy2(monitor_file, path.with_suffix(".monitors.xml"))
