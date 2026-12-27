"""New code must take over in a server that was never restarted."""
import importlib
import sys

import fresh_code


def test_changed_file_is_loaded_again(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(sys, fresh_code.STAMP, None, raising=False)
    f = tmp_path / "candor_probe.py"
    f.write_text("OLD = 1\n")
    fresh_code.drop_old_modules(str(tmp_path))
    first = importlib.import_module("candor_probe")
    assert fresh_code.drop_old_modules(str(tmp_path)) == []          # nothing changed, nothing dropped
    assert importlib.import_module("candor_probe") is first

    f.write_text("OLD = 1\nNEW_NAME = 2\n")
    assert fresh_code.drop_old_modules(str(tmp_path)) == ["candor_probe"]
    importlib.invalidate_caches()
    from candor_probe import NEW_NAME
    assert NEW_NAME == 2
