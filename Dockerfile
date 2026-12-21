# ==================== 第一阶段：构建前端 ====================
FROM --platform=$BUILDPLATFORM alibaba-cloud-linux-3-registry.cn-hangzhou.cr.aliyuncs.com/alinux3/node:20.16 AS frontend-builder

# 前端构建不注入应用版本；展示版本由运行时后端（backend/VERSION / 配置）通过接口提供
WORKDIR /app/frontend
RUN mkdir -p /app/frontend && chown -R node:node /app/frontend
USER node

# 可按需覆盖 npm 镜像，例如：
# docker build --build-arg NPM_REGISTRY=https://registry.npmjs.org .
ARG NPM_REGISTRY=https://registry.npmmirror.com

# 仅复制依赖文件以利用缓存
COPY --chown=node:node frontend/package*.json ./
RUN --mount=type=cache,id=webui-npm,target=/home/node/.npm,uid=1000,gid=1000 \
    npm ci --include=dev --no-audit --no-fund --prefer-offline --registry=${NPM_REGISTRY} --replace-registry-host=always && \
    rm -f /home/node/.npmrc

COPY --chown=node:node frontend/ ./
RUN npm run build && \
    rm -rf node_modules && \
    rm -rf /tmp/* /home/node/.npm /home/node/.cache

FROM ac2-registry.cn-hangzhou.cr.aliyuncs.com/ac2/base:alinux3.2104-py312 AS runtime-base

ARG DNF_TIMEOUT=30
ARG DNF_RETRIES=10
ARG DNF_MAX_PARALLEL_DOWNLOADS=10
ARG DNF_INSTALL_WEAK_DEPS=False
ARG ALINUX_REPO_BASE_URL=https://mirrors.aliyun.com

ARG TARGETARCH
COPY scripts/install-build-tools.sh /usr/local/bin/install-build-tools
RUN sed -i 's/\r$//' /usr/local/bin/install-build-tools && chmod +x /usr/local/bin/install-build-tools
RUN --mount=type=bind,source=build-resources,target=/build-resources \
    --mount=type=cache,id=webui-dnf-${TARGETARCH},target=/var/cache/dnf,sharing=private \
    set -eu; \
    sed -i "s#https\?://mirrors.cloud.aliyuncs.com#${ALINUX_REPO_BASE_URL}#g" /etc/yum.repos.d/*.repo; \
    rm -f /var/lib/rpm/__db*; \
    /usr/local/bin/install-build-tools --runtime; \
    rm -rf /tmp/* /var/tmp/*

FROM runtime-base AS toolchain
RUN --mount=type=bind,source=build-resources,target=/build-resources \
    --mount=type=cache,id=webui-dnf-${TARGETARCH},target=/var/cache/dnf,sharing=private \
    /usr/local/bin/install-build-tools --build

# ARM64 上 psutil 等依赖可能需要编译，先在构建阶段生成 wheel。
FROM toolchain AS python-wheels
ARG PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/
COPY backend/requirements.txt /tmp/requirements.txt
RUN --mount=type=cache,id=webui-pip-${TARGETARCH},target=/root/.cache/pip \
    python3 -m pip wheel --index-url="${PIP_INDEX_URL}" -w /wheels -r /tmp/requirements.txt

FROM toolchain AS engine-builder
WORKDIR /build
COPY backend/default-nginx/ default-nginx/
COPY backend/app/utils/nginx_source.py app/utils/nginx_source.py
COPY scripts/build-default-engines.py ./
RUN python3 build-default-engines.py

# 将应用和依赖安装到独立目录，两个目标复用同一份构建结果。
FROM runtime-base AS payload
RUN --mount=type=bind,from=python-wheels,source=/wheels,target=/wheels \
    mkdir -p /stage/opt/ac2/lib && ln -s lib /stage/opt/ac2/lib64 && \
    python3 -m pip install --root=/stage --no-compile --no-cache-dir --no-index /wheels/*.whl
WORKDIR /stage/app
RUN mkdir -p data/backend data/logs data/ssl data/letsencrypt \
        data/nginx/versions data/nginx/build data/nginx/build_logs nginx backend \
        /stage/var/log /stage/etc && \
    date +%Y%m%d%H%M%S > data/backend/.build_time && \
    ln -s /usr/share/zoneinfo/Asia/Shanghai /stage/etc/localtime && \
    ln -s /app/data/backend backend/data && \
    ln -s /app/data/logs /stage/var/log/nginx && \
    ln -s /app/data/ssl nginx/ssl && \
    ln -s /app/data/nginx/versions nginx/versions && \
    ln -s /app/data/nginx/build_logs nginx/build_logs
COPY docker-entrypoint.sh start.sh
RUN sed -i 's/\r$//' start.sh && chmod +x start.sh
COPY --from=engine-builder /opt/engines/ /stage/opt/engines/
COPY --from=frontend-builder /app/frontend/dist/ backend/static/
COPY backend/ backend/

# 离线自定义编译使用 docker build --target full，直接复用工具链。
FROM toolchain AS full
COPY --from=payload /stage/ /
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 APP_PORT=8000
WORKDIR /app
RUN python3 -m pip check
EXPOSE 8000
CMD ["/app/start.sh"]

# 默认镜像仅在管理员请求自定义编译时安装工具链。
FROM runtime-base AS runtime
COPY --from=payload /stage/ /
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 APP_PORT=8000
WORKDIR /app
RUN python3 -m pip check
EXPOSE 8000
CMD ["/app/start.sh"]
