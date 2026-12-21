#!/bin/sh
# Run real API and engine tests in a disposable container without host ports or data.
set -eu
image=${1:?Usage: scripts/test-runtime.sh IMAGE}
container=$(docker run --network none -d "$image")
trap 'docker rm -fv "$container" >/dev/null' EXIT
check() {
    docker exec -i "$container" python3 - "$1" < "$(dirname "$0")/check-runtime.py"
}
check fresh
docker restart -t 3 "$container" >/dev/null
check tengine
docker restart -t 3 "$container" >/dev/null
check nginx
