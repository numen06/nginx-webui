"""Apply the WebUI defaults to upstream Nginx source before compilation."""

import sys
from pathlib import Path


def hide_server_signature(source_dir: Path) -> None:
    """Suppress the generated Server header and error-page signature in off mode."""
    http = source_dir / "src" / "http"
    server_check = "if (r->headers_out.server == NULL) {"
    hidden_server_check = (
        "if (r->headers_out.server == NULL\n"
        "        && clcf->server_tokens != NGX_HTTP_SERVER_TOKENS_OFF)\n"
        "    {"
    )
    replacements = {
        "ngx_http_header_filter_module.c": (server_check, hidden_server_check, 2),
        "v2/ngx_http_v2_filter_module.c": (server_check, hidden_server_check, 2),
        "v3/ngx_http_v3_filter_module.c": (server_check, hidden_server_check, 2),
        "ngx_http_core_module.c": (
            "ngx_conf_merge_uint_value(conf->server_tokens, prev->server_tokens,\n"
            "                              NGX_HTTP_SERVER_TOKENS_ON);",
            "ngx_conf_merge_uint_value(conf->server_tokens, prev->server_tokens,\n"
            "                              NGX_HTTP_SERVER_TOKENS_OFF);",
            1,
        ),
    }

    updated = {}
    for relative_path, (old, new, count) in replacements.items():
        path = http / relative_path
        if relative_path.startswith(("v2/", "v3/")) and not path.exists():
            continue
        content = path.read_text(encoding="utf-8")
        if content.count(old) == count:
            updated[path] = content.replace(old, new)
        elif content.count(new) != count:
            raise ValueError(f"无法隐藏 Nginx 服务标识，源码结构不匹配: {relative_path}")

    for path, content in updated.items():
        path.write_text(content, encoding="utf-8")

    responses = http / "ngx_http_special_response.c"
    content = responses.read_text(encoding="utf-8")
    if "static u_char ngx_http_error_tail[] =" not in content:
        raise ValueError("无法隐藏错误页服务标识，源码结构不匹配")
    for name in ("nginx", "tengine"):
        content = content.replace(f'"<hr><center>{name}</center>" CRLF\n', '"" CRLF\n')
    content = content.replace('"<hr/>Powered by " TENGINE;', '"";')
    content = content.replace('"<hr/>Powered by " TENGINE_VER_BUILD;', '"";')
    content = content.replace('"<hr/>Powered by ";', '"";')
    responses.write_text(content, encoding="utf-8")

    core = http / "ngx_http_core_module.c"
    content = core.read_text(encoding="utf-8")
    content = content.replace(
        "ngx_conf_merge_uint_value(conf->server_tag_type, prev->server_tag_type,\n"
        "                              NGX_HTTP_SERVER_TAG_ON);",
        "ngx_conf_merge_uint_value(conf->server_tag_type, prev->server_tag_type,\n"
        "                              NGX_HTTP_SERVER_TAG_OFF);",
    )
    content = content.replace(
        "ngx_conf_merge_value(conf->server_info, prev->server_info, 1);",
        "ngx_conf_merge_value(conf->server_info, prev->server_info, 0);",
    )
    core.write_text(content, encoding="utf-8")

    # Only touch the sample pages shipped in the source archive.
    index = source_dir / "html" / "index.html"
    if index.is_file() and "<title>Welcome to nginx!</title>" in index.read_text(encoding="utf-8"):
        index.write_text(
            '<!doctype html>\n<html lang="en"><meta charset="utf-8">\n'
            "<title>Site is running</title><h1>Site is running</h1>\n</html>\n",
            encoding="utf-8",
        )
    error_page = source_dir / "html" / "50x.html"
    if error_page.is_file():
        content = error_page.read_text(encoding="utf-8")
        neutral = content.replace("<p><em>Faithfully yours, nginx.</em></p>\n", "")
        if neutral != content:
            error_page.write_text(neutral, encoding="utf-8")


def configure_command(prefix: Path, custom_configure_args=None) -> list[str]:
    """Keep build-time and WebUI engines relocatable with identical modules."""
    # 默认的configure参数
    default_configure_args = [
        # HTTP核心模块
        "--with-http_ssl_module",  # SSL/TLS支持
        "--with-http_realip_module",  # 真实IP模块
        "--with-http_addition_module",  # 响应添加模块
        "--with-http_sub_module",  # 响应替换模块
        "--with-http_dav_module",  # WebDAV支持
        "--with-http_flv_module",  # FLV流媒体支持
        "--with-http_mp4_module",  # MP4流媒体支持
        "--with-http_gunzip_module",  # Gunzip支持
        "--with-http_gzip_static_module",  # Gzip静态支持
        "--with-http_auth_request_module",  # 认证请求模块
        "--with-http_random_index_module",  # 随机索引模块
        "--with-http_secure_link_module",  # 安全链接模块
        "--with-http_degradation_module",  # 降级模块
        "--with-http_slice_module",  # 切片模块
        "--with-http_stub_status_module",  # 状态模块
        "--with-http_v2_module",  # HTTP/2支持
        # Stream模块（TCP/UDP代理）
        "--with-stream",
        "--with-stream_ssl_module",  # Stream SSL支持
        "--with-stream_realip_module",  # Stream真实IP模块
        "--with-stream_ssl_preread_module",  # Stream SSL预读模块
    ]

    # 合并默认参数和用户自定义参数
    # --prefix 必须由后台决定，用户不能覆盖
    configure_cmd = [
        "./configure", f"--prefix={prefix}",
        "--sbin-path=sbin/nginx", "--conf-path=conf/nginx.conf", "--pid-path=logs/nginx.pid",
    ]

    # 添加默认参数
    configure_cmd.extend(default_configure_args)

    # 添加用户自定义参数（排除--prefix，因为由后台决定）
    if custom_configure_args:
        for arg in custom_configure_args:
            arg = arg.strip()
            if arg and not arg.startswith(("--prefix", "--sbin-path", "--conf-path", "--pid-path")):
                configure_cmd.append(arg)
    return configure_cmd


if __name__ == "__main__":
    hide_server_signature(Path(sys.argv[1]))
