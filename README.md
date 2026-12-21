# Nginx WebUI

通过浏览器管理 Nginx 和 Tengine。可以编辑站点配置、测试并重载服务，管理 HTTPS 证书、阿里云 DNS 解析和静态文件，也可以查看访问日志与流量统计。

**当前正式版 [1.2.1](release-notes/1.2.1.md)** · [快速部署](#快速部署) · [界面预览](#界面预览) · [备份和升级](#备份和升级) · [历史版本](release-notes/)

## 快速部署

官方镜像支持 Linux amd64 和 arm64。全新安装默认启动 **Nginx 1.31.10**，可在引擎管理中切换到 **Tengine 3.2.0-rc6**。两套引擎已预编译，镜像内也包含对应源码。拉取镜像后，首次启动和切换无需联网或重新编译。

已有部署沿用上次运行的引擎和站点配置。特别是从 1.2.0 升级时，正在运行的 Tengine 会继续运行。如需改用 Nginx，请在升级后手动切换。

在已安装 Docker 的服务器上运行，先确认 `80`、`443` 和 `8000` 端口可用。

```bash
docker run -d \
  --name nginx-webui \
  --restart unless-stopped \
  -p 80:80 \
  -p 443:443 \
  -p 8000:8000 \
  -v /opt/nginx-webui/data:/app/data \
  registry.cn-shanghai.aliyuncs.com/numen/nginx-webui:1.2.1
```

1. 打开 `http://服务器IP:8000`，用户名为 `admin`。在服务器终端运行以下命令查看初始密码。

   ```bash
   docker exec nginx-webui cat /app/data/backend/initial-admin-password
   ```

2. 登录后，在右上角进入 **用户中心** 设置自己的密码。
3. 打开 **引擎管理** 查看当前版本。按需切换到 Tengine，容器重启后会恢复上次选择。

`80` 和 `443` 用于站点访问。`8000` 是管理端口，建议仅向管理网络开放。

也可以使用仓库中的 [Docker Compose 配置](docker-compose.yml)。如需限制管理端口的监听地址，可在运行命令前设置 `WEBUI_BIND_IP`。

```bash
docker compose pull nginx-webui
docker compose up -d --no-build nginx-webui
```

### 离线安装

无法访问镜像仓库时，可在 [Gitee 发行版](https://gitee.com/numen06/nginx-webui/releases/tag/v1.2.1) 下载适合服务器架构的两个分卷和 `SHA256SUMS.txt`。按照 [离线导入说明](release-notes/1.2.1.md#离线导入) 合并、校验并导入镜像，再运行上面的部署命令。

## 国产化引擎支持

Nginx 和 Tengine 使用同一套管理界面，配置编辑、证书、日志、文件和备份操作一致。[Tengine 项目说明](https://github.com/alibaba/tengine)

| 引擎 | 内置版本 | 使用方式 |
| --- | --- | --- |
| Nginx | 1.31.10 | 全新安装默认运行 |
| Tengine | 3.2.0-rc6，预发布 | 在引擎管理中按需切换 |

**Tengine 3.2.0-rc6 仍是上游候选版本，官方提示暂勿用于生产。正式业务部署可在引擎管理中选择 Nginx，Tengine 用于测试和项目验收。** [Tengine RC6 发布说明](https://github.com/alibaba/tengine/releases/tag/3.2.0-rc6)

切换时进入 **引擎管理**，选择已编译的目标版本，点击 **切换使用**。系统会携带当前站点配置、静态文件和配置草稿，先用目标引擎检查配置，再停止原引擎并启动目标。配置不兼容时显示具体错误，启动失败时尝试恢复原引擎。切换可能短暂中断访问，长连接最多等待 10 秒后关闭。

镜像提供 Linux amd64 和 arm64 两种架构。项目使用麒麟、统信、openEuler 或国产 CPU 时，需要在对应环境完成适配验收。本版提供基于 OpenSSL 的常规 HTTPS，国密 HTTPS 需要配套 Tongsuo、国密证书和专项验证。

升级时保留已有运行版和站点配置。若数据目录中的同名源码包与镜像中的版本不一致，系统会保留现有文件，管理员可在 **引擎管理** 中手动编译。[1.2.1 升级说明](release-notes/1.2.1.md)

## 日常怎么用

| 任务 | 在哪里操作 |
| --- | --- |
| 添加站点或修改反向代理 | **配置管理**。点击 **新建站点** 或选择已有站点。编辑后先 **保存**、再 **测试**，通过后点击 **重新装载**。需要恢复时，选择备份版本并点击 **回滚备份**。 |
| 给站点开 HTTPS | **证书管理**。点击 **申请证书** 或 **上传证书**。用 HTTP 验证时，域名需指向这台服务器，且公网可访问 `80`。通配符域名使用 DNS 验证。证书就绪后，在站点配置中引用证书，再测试并重载。 |
| 排查 404、502 或访问变慢 | 先在 **仪表盘** 查看运行状态和请求统计，再到 **日志查看** 按时间或关键词找出相关的访问日志和错误日志。 |
| 上传或编辑站点文件 | 打开 **文件管理**，可以浏览目录、上传、下载和编辑文件。 |
| 查看运行版本 | 登录后打开 **引擎管理**，查看实际运行版本和构建记录。 |

证书列表可以查看到期时间和自动续签状态。已有证书搬家时，可使用 [证书迁移与自动续签](docs/cert-migration.md)。

### 阿里云 DNS 解析管理

管理员在 **证书 DNS 配置** 保存凭据和 DNS 主域名后，可进入 **阿里云 DNS 解析** 管理该域名的记录。支持查看、新增、编辑、复制和删除。复制操作会以原记录为模板创建新记录。管理 `_acme-challenge` 记录时，界面会明确提示其对证书签发和续签的影响，并要求二次确认。阿里云锁定的记录不能编辑或删除。

AccessKey Secret 只保存在服务器数据目录，页面不会回显。建议使用仅有目标域名所需 DNS 权限的 RAM 用户。查询、添加、更新和删除记录需要相应的阿里云 API 权限。不要将 AccessKey 写入 README、截图或 Git 仓库。

## 界面预览

引擎管理和配置管理截图来自 1.2.1 正式镜像，其余截图使用演示数据。点击截图可查看仓库原图，也可以直接浏览 [docs 目录](docs/)。

### 引擎管理

[![Nginx 与 Tengine 并行管理和切换](https://gitee.com/numen06/nginx-webui/releases/download/v1.2.1/engines.png)](docs/engines.png)

### 仪表盘

[![查看 Nginx 运行状态、请求统计和主机资源](https://gitee.com/numen06/nginx-webui/releases/download/v1.2.1/dashboard.jpg)](docs/dashboard.jpg)

### 配置管理

[![编辑站点配置，保存后测试并重载](https://gitee.com/numen06/nginx-webui/releases/download/v1.2.1/config.jpg)](docs/config.jpg)

### 证书管理

[![查看证书到期时间和自动续签状态](https://gitee.com/numen06/nginx-webui/releases/download/v1.2.1/certificates.jpg)](docs/certificates.jpg)

### 首次设置向导

[![首次部署时的 Nginx 设置向导](https://gitee.com/numen06/nginx-webui/releases/download/v1.2.1/nginx-setup.jpg)](docs/nginx-setup.jpg)

### 阿里云 DNS 解析

[![阿里云 DNS 解析管理演示](https://gitee.com/numen06/nginx-webui/releases/download/v1.2.1/aliyun-dns-records.jpg)](docs/aliyun-dns-records.jpg)

## 备份和升级

1. 记下当前镜像标签、端口映射、数据挂载路径及运行引擎。备份配置、证书、站点文件和数据库。复制整个数据目录时，应先停止写入并安排维护窗口。
2. 将镜像更新到 `registry.cn-shanghai.aliyuncs.com/numen/nginx-webui:1.2.1`，保持原有挂载与端口设置，重新创建容器。请勿清空 `/app/data`。
3. 检查 `/api/health` 返回的 JSON，确认 `status` 为 `ok`、`config_loaded` 为 `true`。登录后检查引擎、站点、反向代理和证书。详见 [1.2.1 升级及回退说明](release-notes/1.2.1.md)。

如果刚启动时打不开页面，运行 `docker logs --tail 100 nginx-webui` 查看进度。使用 Compose 部署时，运行 `docker compose logs --tail 100 nginx-webui`。

## 用当前源码构建镜像

全新安装默认使用 **Nginx 1.31.10**。可选的 **Tengine 3.2.0-rc6** 和 Nginx 均已在镜像构建阶段编译完成。两套引擎的可执行文件和源码包都在镜像中，首次启动和引擎切换均可离线完成。

```bash
docker build -t nginx-webui:local .
```

如果还需要在断网环境下自定义编译参数或编译其他版本，可改用 `docker build --target full -t nginx-webui:local .`。默认镜像只在管理员主动请求源码编译时联网安装编译工具。安装的工具保留在当前容器可写层，重建容器后需重新安装。

### 国内源和 APP2docker 资源包

前端默认用 npmmirror，Python 和 Alibaba Cloud Linux 默认用阿里云镜像。可用 Docker 构建参数 `NPM_REGISTRY`、`PIP_INDEX_URL`、`ALINUX_REPO_BASE_URL` 覆盖。首次构建仍需访问基础镜像仓库、npm 和 PyPI 镜像。

在 APP2docker 的 amd64 构建中，可选用以下两个资源包。勾选解压，将两个包的目标目录都设为 `build-resources/`。本地构建也可以直接将它们解压到同一目录。

| 资源包 | 解压后的相对目录 |
| --- | --- |
| `nginx-webui-alinux3-amd64-runtime-7efbf37118.zip` | `alinux3-amd64/runtime/` |
| `nginx-webui-alinux3-amd64-toolchain-cd593a363a.zip` | `alinux3-amd64/toolchain/` |

每个目录包含 RPM 文件和 `SHA256SUMS`。构建时校验文件摘要和 RPM 签名，关闭在线软件源安装这两组依赖。资源包不会写入最终镜像。未提供对应架构的资源目录时，构建会自动使用在线源。若只提供部分文件或校验失败，构建会停止。基础镜像或系统依赖变化后，请更新两组资源包，或移走对应架构目录后联网构建。

## 离线回归测试

运行 `scripts/test-runtime.sh nginx-webui:local`。脚本会启动独立的断网容器，检查双引擎、登录和权限、配置校验与重载、文件传输与解压、静态站点部署、日志查询、引擎切换及重启恢复。完整镜像还会测试编译失败恢复和自定义编译。测试结束后自动删除临时容器。

[本地开发指南](QUICKSTART.md) · [历史版本](release-notes/) · [MIT 许可证](LICENSE)
