from pathlib import Path

from app import main
from app.routers import nginx_manager


def test_builtin_source_is_registered_when_production_version_already_exists(
    tmp_path: Path,
    monkeypatch,
):
    versions_root = tmp_path / "versions"
    build_root = tmp_path / "build"
    default_tar = tmp_path / "default-nginx" / "nginx-1.31.8.tar.gz"
    last_executable = versions_root / "last" / "sbin" / "nginx"
    default_tar.parent.mkdir(parents=True)
    default_tar.write_bytes(b"builtin nginx source")
    last_executable.parent.mkdir(parents=True)
    last_executable.write_bytes(b"existing production nginx")

    monkeypatch.setattr(
        main,
        "_get_install_path",
        lambda version: versions_root / version,
    )
    monkeypatch.setattr(
        main,
        "_get_nginx_executable",
        lambda path: path / "sbin" / "nginx",
    )
    monkeypatch.setattr(main, "_get_default_nginx_tar_path", lambda: default_tar)
    monkeypatch.setattr(
        nginx_manager,
        "_get_source_tar_path",
        lambda version: build_root / f"nginx-{version}.tar.gz",
    )

    def ensure_nginx_dirs():
        versions_root.mkdir(parents=True, exist_ok=True)
        build_root.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(nginx_manager, "_ensure_nginx_dirs", ensure_nginx_dirs)

    compile_calls = []
    upgrade_calls = []
    monkeypatch.setattr(
        main,
        "_compile_nginx_from_source",
        lambda *args: compile_calls.append(args),
    )
    monkeypatch.setattr(
        nginx_manager,
        "_upgrade_to_production_version",
        lambda version: upgrade_calls.append(version),
    )

    main._ensure_last_nginx_from_default_tar()

    registered_tar = build_root / "nginx-1.31.8.tar.gz"
    assert registered_tar.read_bytes() == default_tar.read_bytes()
    assert last_executable.read_bytes() == b"existing production nginx"
    assert compile_calls == []
    assert upgrade_calls == []


def test_builtin_tengine_is_prepared_once_without_switching_existing_engine(tmp_path, monkeypatch):
    from types import SimpleNamespace

    versions_root = tmp_path / 'versions'
    build_root = tmp_path / 'build'
    source = tmp_path / 'builtin' / 'tengine-3.2.0-rc6.tar.gz'
    source.parent.mkdir()
    source.write_bytes(b'builtin tengine source')
    versions_root.mkdir()
    build_root.mkdir()
    marker = versions_root / '.last_started_version'
    monkeypatch.setattr(main, '_PREBUILT_ROOT', tmp_path / 'no-prebuild')
    marker.write_text('last')
    monkeypatch.setattr(main, '_get_default_tengine_tar_path', lambda: source)
    monkeypatch.setattr(main, '_get_install_path', lambda version: versions_root / version)
    monkeypatch.setattr(nginx_manager, '_ensure_nginx_dirs', lambda: None)
    monkeypatch.setattr(nginx_manager, '_get_source_tar_path', lambda version: build_root / f'{version}.tar.gz')
    calls = []

    def compile_source(archive, version, *args):
        calls.append((archive, version))
        executable = versions_root / version / 'sbin' / 'nginx'
        executable.parent.mkdir(parents=True)
        executable.write_bytes(b'compiled tengine with custom modules')
        return SimpleNamespace(success=True)

    monkeypatch.setattr(main, '_compile_nginx_from_source', compile_source)
    assert main._ensure_tengine_from_default_tar() == 'tengine-3.2.0-rc6'
    assert main._ensure_tengine_from_default_tar() == 'tengine-3.2.0-rc6'
    archive = build_root / source.name
    assert archive.read_bytes() == source.read_bytes()
    assert calls == [(archive, 'tengine-3.2.0-rc6')]
    assert marker.read_text() == 'last'
    assert (versions_root / 'tengine-3.2.0-rc6/sbin/nginx').read_bytes() == b'compiled tengine with custom modules'


def test_failed_builtin_registration_does_not_publish_partial_archive(tmp_path, monkeypatch):
    build_root = tmp_path / 'build'
    build_root.mkdir()
    source = tmp_path / 'nginx-1.31.9.tar.gz'
    source.write_bytes(b'source')
    monkeypatch.setattr(nginx_manager, '_ensure_nginx_dirs', lambda: None)
    monkeypatch.setattr(nginx_manager, '_get_source_tar_path', lambda version: build_root / source.name)

    def fail_copy(source, destination):
        Path(destination).write_bytes(b'partial')
        raise OSError('disk full')

    monkeypatch.setattr(main.shutil, 'copy2', fail_copy)
    assert main._register_builtin_source(source, '1.31.9') is None
    assert list(build_root.iterdir()) == []


def test_prebuilt_requires_matching_source_and_empty_target(tmp_path, monkeypatch):
    import hashlib

    version = "1.31.10"
    bundle = tmp_path / "engines"
    target = tmp_path / "versions" / version
    source = tmp_path / "nginx.tar.gz"
    binary = bundle / version / "sbin/nginx"
    binary.parent.mkdir(parents=True)
    binary.write_bytes(b"prebuilt")
    binary.chmod(0o755)
    (bundle / f"{version}.sha256").write_text(hashlib.sha256(b"stock").hexdigest())
    monkeypatch.setattr(main, "_PREBUILT_ROOT", bundle)
    monkeypatch.setattr(main, "_get_install_path", lambda v: target)
    monkeypatch.setattr(nginx_manager, "_update_nginx_config_for_version", lambda *args: None)
    monkeypatch.setattr(main, "_compile_nginx_from_source", lambda *args: 1 / 0)

    source.write_bytes(b"custom")
    assert not main._prepare_builtin_engine(source, version)
    assert not target.exists()
    source.write_bytes(b"stock")
    assert main._prepare_builtin_engine(source, version)
    assert (target / "sbin/nginx").read_bytes() == b"prebuilt"
    assert (target / ".nginx-version").read_text() == version
    (target / "sbin/nginx").unlink()
    (target / "config").write_text("custom")
    assert not main._prepare_builtin_engine(source, version)
    assert (target / "config").read_text() == "custom"


def test_failed_recompile_keeps_existing_engine_and_removes_workspace(tmp_path, monkeypatch):
    versions = tmp_path / "versions"
    build = tmp_path / "build"
    build.mkdir()
    source = build / "nginx-1.31.10.tar.gz"
    source.write_bytes(b"broken")
    original = versions / "1.31.10/sbin/nginx"
    original.parent.mkdir(parents=True)
    original.write_bytes(b"keep")
    monkeypatch.setattr(nginx_manager, "_get_versions_root", lambda: versions)
    monkeypatch.setattr(nginx_manager, "_get_build_root", lambda: build)
    monkeypatch.setattr(nginx_manager, "_ensure_nginx_dirs", lambda: None)
    monkeypatch.setattr(nginx_manager, "_write_build_log", lambda *args: tmp_path / "log")
    monkeypatch.setattr(nginx_manager, "_find_pid_for_version", lambda *args: None)
    result = nginx_manager._compile_nginx_from_source(source, "1.31.10")
    assert not result.success
    assert original.read_bytes() == b"keep"
    assert list(build.iterdir()) == [source]
    assert not list(versions.glob(".install-*"))
