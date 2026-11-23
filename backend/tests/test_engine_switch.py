from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.routers import nginx_manager as manager
from app.utils import nginx_versions


@pytest.fixture
def engines(tmp_path, monkeypatch):
    root = tmp_path / 'versions'
    source = root / 'last'
    target = root / 'tengine-3.2.0-rc6'
    for directory, engine in [(source, '1.31.8'), (target, 'tengine-3.2.0-rc6')]:
        for name in ['sbin', 'conf/conf.d', 'html', '.webui/pending-conf']:
            (directory / name).mkdir(parents=True, exist_ok=True)
        (directory / 'sbin/nginx').touch()
        (directory / '.nginx-version').write_text(engine)
        (directory / 'conf/nginx.conf').write_text('events {}\nhttp { include conf.d/*.conf; }')
        (directory / 'conf/conf.d/site.conf').write_text(f'root {directory}/html;')
        (directory / 'html/index.html').write_text(directory.name)
        (directory / '.webui/pending-conf/nginx.conf').write_text('draft ' + directory.name)
    marker = root / '.last_started_version'
    marker.write_text('last')
    running = {source}
    calls = []
    monkeypatch.setattr(manager, '_get_versions_root', lambda: root)
    monkeypatch.setattr(manager, '_find_pid_for_version', lambda path: 100 if path in running else None)
    monkeypatch.setattr(manager, '_list_all_versions', lambda: [
        SimpleNamespace(directory=path.name, running=path in running) for path in [source, target]
    ])

    def stop(path):
        calls.append(('stop', path))
        running.discard(path)

    def start(path):
        calls.append(('start', path))
        running.add(path)

    monkeypatch.setattr(manager, '_stop_and_wait', stop)
    monkeypatch.setattr(manager, '_start_and_verify', start)
    monkeypatch.setattr(manager, '_run_engine_command', lambda path, *args: calls.append(('test', path)))
    return SimpleNamespace(root=root, source=source, target=target, marker=marker, running=running, calls=calls)


def test_switch_carries_live_site_and_draft_and_can_switch_back(engines):
    result = manager._switch_engine_internal(engines.target.name)
    assert result['success']
    assert engines.running == {engines.target}
    assert engines.calls[0] == ('test', engines.target)
    assert (engines.target / 'conf/conf.d/site.conf').read_text() == f'root {engines.target}/html;'
    assert (engines.target / 'html/index.html').read_text() == 'last'
    assert (engines.target / '.webui/pending-conf/nginx.conf').read_text() == 'draft last'
    assert (engines.target / '.nginx-version').read_text() == engines.target.name
    assert engines.marker.read_text() == engines.target.name
    assert (Path(result['backup_path']) / 'html/index.html').read_text() == engines.target.name
    assert manager._switch_engine_internal('last')['success']
    assert engines.running == {engines.source}
    assert engines.marker.read_text() == 'last'
    assert (engines.source / 'conf/conf.d/site.conf').read_text() == f'root {engines.source}/html;'


def test_incompatible_configuration_keeps_source_running_and_restores_target(engines, monkeypatch):
    def incompatible(*args):
        raise RuntimeError('unknown directive check')

    monkeypatch.setattr(manager, '_run_engine_command', incompatible)
    result = manager._switch_engine_internal(engines.target.name)
    assert not result['success']
    assert 'unknown directive check' in result['message']
    assert engines.running == {engines.source}
    assert engines.calls == []
    assert engines.marker.read_text() == 'last'
    assert (engines.target / 'html/index.html').read_text() == engines.target.name
    assert (engines.target / '.webui/pending-conf/nginx.conf').read_text() == 'draft ' + engines.target.name


def test_failed_start_recovers_source_and_target_files(engines, monkeypatch):
    def start(path):
        if path == engines.target:
            raise RuntimeError('bind failed')
        engines.running.add(path)

    monkeypatch.setattr(manager, '_start_and_verify', start)
    result = manager._switch_engine_internal(engines.target.name)
    assert not result['success']
    assert '已恢复原引擎' in result['message']
    assert engines.running == {engines.source}
    assert engines.marker.read_text() == 'last'
    assert (engines.target / 'html/index.html').read_text() == engines.target.name


def test_engine_operations_reject_concurrent_mutation(engines):
    with manager._engine_operation():
        with pytest.raises(HTTPException) as failure:
            manager._switch_engine_internal(engines.target.name)
    assert failure.value.status_code == 409
    assert engines.running == {engines.source}


def test_tengine_identity_preserves_release_candidate_and_core_version(tmp_path, monkeypatch):
    (tmp_path / 'sbin').mkdir()
    (tmp_path / 'sbin/nginx').touch()
    (tmp_path / '.nginx-version').write_text('tengine-3.2.0-rc6')
    monkeypatch.setattr(nginx_versions.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(
        stdout='', stderr='Tengine version: Tengine/3.2.0\nnginx version: nginx/1.31.9\n'
    ))
    assert nginx_versions.get_engine_info(tmp_path) == {
        'engine': 'tengine', 'version': '3.2.0-rc6', 'core_version': '1.31.9'
    }


def test_tengine_source_namespace_is_separate(engines, monkeypatch):
    monkeypatch.setattr(manager, '_get_build_root', lambda: engines.root / 'build')
    assert manager._infer_version_from_filename('tengine-3.1.0.tar.gz') == 'tengine-3.1.0'
    assert manager._get_source_tar_path('tengine-3.1.0').name == 'tengine-3.1.0.tar.gz'
    assert manager._get_source_tar_path('1.31.8').name == 'nginx-1.31.8.tar.gz'
    with pytest.raises(HTTPException):
        manager._get_source_tar_path('../last')


def test_long_connections_have_a_bounded_shutdown(tmp_path, monkeypatch):
    calls = []
    clock = iter([0, 11, 11])
    running = {tmp_path}
    monkeypatch.setattr(manager.time, 'monotonic', lambda: next(clock))
    monkeypatch.setattr(manager, '_find_pid_for_version', lambda path: 100 if path in running else None)

    def command(path, *arguments):
        calls.append(arguments)
        if arguments == ('-s', 'stop'):
            running.discard(path)

    monkeypatch.setattr(manager, '_run_engine_command', command)
    manager._stop_and_wait(tmp_path)
    assert calls == [('-s', 'quit'), ('-s', 'stop')]
    assert not running
