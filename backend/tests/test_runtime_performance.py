import io
from datetime import datetime

import pytest

from app.routers import files, logs, statistics_v2 as statistics


def test_upload_is_bounded_and_does_not_publish_partial_data(tmp_path):
    target = tmp_path / "site.zip"
    target.write_bytes(b"keep")

    class FailingStream(io.BytesIO):
        def read(self, size=-1):
            assert 0 < size <= 1024 * 1024
            if self.tell():
                raise OSError("upload interrupted")
            return super().read(size)

    with pytest.raises(OSError):
        files._save_upload(FailingStream(b"partial"), target)
    assert target.read_bytes() == b"keep"
    assert list(tmp_path.iterdir()) == [target]


def test_log_tail_respects_window_utf8_and_pagination(tmp_path):
    path = tmp_path / "access.log"
    lines = [f"{index} 请求记录" + "字" * 30 for index in range(3100)]
    path.write_bytes("\r\n".join(lines).encode())
    result = logs.read_log_file(str(path), lines=10, offset=4)
    assert result["total_lines"] == 2000
    assert result["lines"] == lines[-14:-4]
    assert logs._read_tail(path) == lines[-2000:]
    path.write_bytes(b"x" * (9 * 1024 * 1024) + b"\nlast\n")
    assert logs._read_tail(path) == ["last"]


def test_statistics_keep_total_and_limit_saved_samples(tmp_path, monkeypatch):
    path = tmp_path / "access.log"
    stamp = datetime.now().strftime("%d/%b/%Y:%H:%M:%S")
    row = f'127.0.0.1 - - [{stamp} +0800] "GET /missing HTTP/1.1" 404 8 "-" "agent"\n'
    path.write_text(row * 300 + "malformed\n")
    saved = []
    monkeypatch.setattr(statistics, "_state_manager", statistics.AnalysisStateManager())
    monkeypatch.setattr(statistics, "_resolve_access_log_path", lambda: path)
    monkeypatch.setattr(statistics, "_resolve_error_log_path", lambda: tmp_path / "error.log")
    monkeypatch.setattr(statistics, "save_statistics_5min", lambda t, data: saved.append(data))
    assert statistics.analyze_logs_simple(full=True)["analyzed_lines"] == 300
    assert saved[0]["summary"]["attack_count"] == 300
    assert len(saved[0]["attacks"]) == 50
    assert saved[0]["attacks"][0]["attacks"] == ["资源不存在"]
