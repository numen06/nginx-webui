from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest

from app.utils.nginx_versions import process_belongs_to_version


@pytest.mark.parametrize(
    'arguments,worker_arguments,status,expected',
    [
        (['nginx: master process /versions/selected/sbin/nginx -p /versions/selected/'],
         None, psutil.STATUS_SLEEPING, True),
        (['/usr/bin/qemu-x86_64', '/versions/selected/sbin/nginx', '-p', '/versions/selected/'],
         ['/usr/bin/qemu-x86_64', '/versions/selected/sbin/nginx'], psutil.STATUS_SLEEPING, True),
        # An emulated worker retains the same argv, but has no worker children.
        (['/usr/bin/qemu-x86_64', '/versions/selected/sbin/nginx'],
         None, psutil.STATUS_SLEEPING, False),
        (['nginx: master process /versions/other/sbin/nginx'],
         None, psutil.STATUS_SLEEPING, False),
        (['nginx: master process /versions/selected/sbin/nginx'],
         None, psutil.STATUS_ZOMBIE, False),
        (['/usr/bin/qemu-x86_64', '/versions/selected/sbin/nginx'],
         ['/versions/other/sbin/nginx'], psutil.STATUS_SLEEPING, False),
        # An executable path mentioned inside another argument is insufficient.
        (['/usr/bin/qemu-x86_64', '--log=/versions/selected/sbin/nginx'],
         ['/versions/selected/sbin/nginx'], psutil.STATUS_SLEEPING, False),
    ],
    ids=['native-master', 'emulated-master', 'worker', 'other-version', 'zombie',
         'unrelated-child', 'path-only-in-argument'],
)
def test_master_identity_requires_matching_live_process_tree(
    monkeypatch, arguments, worker_arguments, status, expected,
):
    workers = [] if worker_arguments is None else [SimpleNamespace(
        name=lambda: 'nginx', cmdline=lambda: worker_arguments,
        status=lambda: psutil.STATUS_SLEEPING,
    )]
    process = SimpleNamespace(
        cmdline=lambda: arguments, name=lambda: 'nginx',
        status=lambda: status, children=lambda: workers,
    )
    monkeypatch.setattr(psutil, 'Process', lambda pid: process)
    assert process_belongs_to_version(123, Path('/versions/selected')) is expected
