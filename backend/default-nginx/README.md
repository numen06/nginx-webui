# 默认引擎源码包

镜像内置 Nginx 和 Tengine 的可执行文件及对应源码包。全新安装默认启动 Nginx，可在“引擎管理”中切换到 Tengine。首次启动和切换均可离线完成。

| 引擎 | 内置版本 | 来源 |
| --- | --- | --- |
| Nginx | 1.31.10 | https://nginx.org/download/nginx-1.31.10.tar.gz |
| Tengine | 3.2.0-rc6（预发布） | https://github.com/alibaba/tengine/archive/refs/tags/3.2.0-rc6.tar.gz |

Tengine 3.2.0-rc6 用于国产化接入测试和验收。官方仍将其标记为预发布，官方提示候选版本暂勿用于生产。正式业务可切换到内置 Nginx。界面会显示“内置”和“预发布”标签。

已有数据目录启动时，会登记内置源码包并准备缺少的内置版本。已经编译的同名版本及当前运行引擎沿用原有数据，切换由管理员在页面操作。

`Dockerfile` 在构建阶段编译、精简并测试两种引擎。管理员自定义编译时，默认镜像首次需要联网安装工具链。离线自定义编译可使用 `docker build --target full` 构建完整镜像。`/app/data` 持久化目录保存编译结果，后续启动复用。
