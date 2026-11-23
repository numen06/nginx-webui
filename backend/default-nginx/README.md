# 默认引擎源码包

镜像各内置一份 Nginx 和 Tengine 源码包。首次启动自动编译，全新安装默认启动 Tengine，可在“引擎管理”中切换到 Nginx。首次启动需要等待两种引擎准备完成。

| 引擎 | 内置版本 | 来源 |
| --- | --- | --- |
| Nginx | 1.31.10 | https://nginx.org/download/nginx-1.31.10.tar.gz |
| Tengine | 3.2.0-rc6（预发布） | https://github.com/alibaba/tengine/archive/refs/tags/3.2.0-rc6.tar.gz |

Tengine 3.2.0-rc6 用于国产化接入测试和验收。官方仍将其标记为预发布，官方提示候选版本暂勿用于生产。正式业务可切换到内置 Nginx。界面会显示“内置”和“预发布”标签。

已有数据目录启动时，会登记内置源码包并准备缺少的 Tengine 版本。已经编译的同名版本及当前运行引擎沿用原有数据，切换由管理员在页面操作。

`Dockerfile` 校验两份源码包均已进入镜像，首次编译可离线进行。`/app/data` 持久化目录保存编译结果，后续启动复用。
