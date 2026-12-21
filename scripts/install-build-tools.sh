#!/bin/sh
set -eu
mode=${1:-}
case "$mode" in
    --runtime)
        group=runtime
        set -- tar ca-certificates pcre zlib openssl curl wget iproute iputils net-tools git-core certbot python3-certbot-nginx ;;
    --build|'')
        group=toolchain
        set -- gcc gcc-c++ make pcre-devel zlib-devel openssl-devel ;;
    *) echo "Unsupported install mode: $mode" >&2; exit 2 ;;
esac

# Only build stages can use the bind-mounted package set. Never ship it in the image.
resources=/build-resources/alinux3-${TARGETARCH:-unknown}
if [ -n "$mode" ] && [ -d "$resources" ]; then
    cd "$resources/$group"
    sha256sum --check --quiet SHA256SUMS
    rpm --import /etc/pki/rpm-gpg/RPM-GPG-KEY-ANOLIS
    dnf install -y --disablerepo='*' --setopt=localpkg_gpgcheck=1 \
        --setopt=install_weak_deps=False --setopt=tsflags=nodocs ./*.rpm
    rpm -q "$@" >/dev/null
else
    dnf install -y --setopt=install_weak_deps="${DNF_INSTALL_WEAK_DEPS:-False}" --setopt=tsflags=nodocs \
        --setopt=timeout="${DNF_TIMEOUT:-30}" --setopt=retries="${DNF_RETRIES:-3}" \
        --setopt=max_parallel_downloads="${DNF_MAX_PARALLEL_DOWNLOADS:-10}" "$@"
fi
if [ -z "$mode" ]; then dnf clean all; fi
