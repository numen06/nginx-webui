"""Manage records in the zone configured for certificate DNS verification."""

import json
import re
from typing import Any, Dict

from app.utils.aliyun_dns import _client


SUPPORTED_TYPES = {"A", "AAAA", "CNAME", "TXT", "MX"}
_RR_RE = re.compile(r"^(?:@|\*|[a-zA-Z0-9_*\-]+(?:\.[a-zA-Z0-9_*\-]+)*)$")
_RECORD_ID_RE = re.compile(r"^[0-9]+$")


def _is_acme_record(rr: str) -> bool:
    return rr.lower() == "_acme-challenge" or rr.lower().startswith("_acme-challenge.")


def _call(credentials: Dict[str, str], request: Any) -> Dict[str, Any]:
    request.set_protocol_type("https")
    return json.loads(_client(credentials).do_action_with_exception(request))


def _validate_record(
    rr: str, record_type: str, value: str, ttl: int, priority: int, line: str,
    allow_acme: bool = False,
) -> None:
    if not _RR_RE.fullmatch(rr) or len(rr) > 253:
        raise ValueError("主机记录格式不正确")
    if _is_acme_record(rr) and not allow_acme:
        raise ValueError("操作证书验证记录需要二次确认")
    if record_type not in SUPPORTED_TYPES:
        raise ValueError("暂不支持此记录类型的编辑")
    if not value.strip() or len(value) > 2048:
        raise ValueError("记录值不能为空且不能超过 2048 字符")
    if not 60 <= ttl <= 86400:
        raise ValueError("TTL 必须在 60 到 86400 秒之间")
    if record_type == "MX" and not 1 <= priority <= 50:
        raise ValueError("MX 优先级必须在 1 到 50 之间")
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,50}", line):
        raise ValueError("解析线路代码格式不正确")


def list_records(credentials: Dict[str, str], page: int = 1, page_size: int = 20) -> Dict[str, Any]:
    from aliyunsdkalidns.request.v20150109.DescribeDomainRecordsRequest import DescribeDomainRecordsRequest

    request = DescribeDomainRecordsRequest()
    request.set_DomainName(credentials["zone"])
    request.set_PageNumber(page)
    request.set_PageSize(page_size)
    result = _call(credentials, request)
    return {
        "zone": credentials["zone"],
        "total": int(result.get("TotalCount") or 0),
        "records": result.get("DomainRecords", {}).get("Record", []),
    }


def get_record(credentials: Dict[str, str], record_id: str) -> Dict[str, Any]:
    from aliyunsdkalidns.request.v20150109.DescribeDomainRecordInfoRequest import DescribeDomainRecordInfoRequest

    if not _RECORD_ID_RE.fullmatch(record_id):
        raise ValueError("无效的解析记录 ID")
    request = DescribeDomainRecordInfoRequest()
    request.set_RecordId(record_id)
    record = _call(credentials, request)
    if record.get("DomainName", "").lower().rstrip(".") != credentials["zone"]:
        raise ValueError("解析记录不属于当前配置的 DNS 主域名")
    return record


def add_record(credentials: Dict[str, str], data: Dict[str, Any], allow_acme: bool = False) -> str:
    from aliyunsdkalidns.request.v20150109.AddDomainRecordRequest import AddDomainRecordRequest

    _validate_record(data["rr"], data["type"], data["value"], data["ttl"], data["priority"], data["line"], allow_acme)
    request = AddDomainRecordRequest()
    request.set_DomainName(credentials["zone"])
    request.set_RR(data["rr"])
    request.set_Type(data["type"])
    request.set_Value(data["value"])
    request.set_TTL(data["ttl"])
    request.set_Line(data["line"])
    if data["type"] == "MX":
        request.set_Priority(data["priority"])
    return str(_call(credentials, request)["RecordId"])


def update_record(credentials: Dict[str, str], record_id: str, data: Dict[str, Any], allow_acme: bool = False) -> None:
    from aliyunsdkalidns.request.v20150109.UpdateDomainRecordRequest import UpdateDomainRecordRequest

    existing = get_record(credentials, record_id)
    if existing.get("Locked"):
        raise ValueError("阿里云已锁定此记录，不能修改")
    if _is_acme_record(existing["RR"]) and not allow_acme:
        raise ValueError("操作证书验证记录需要二次确认")
    _validate_record(data["rr"], data["type"], data["value"], data["ttl"], data["priority"], data["line"], allow_acme)
    request = UpdateDomainRecordRequest()
    request.set_RecordId(record_id)
    request.set_RR(data["rr"])
    request.set_Type(data["type"])
    request.set_Value(data["value"])
    request.set_TTL(data["ttl"])
    request.set_Line(data["line"])
    if data["type"] == "MX":
        request.set_Priority(data["priority"])
    _call(credentials, request)


def delete_record(credentials: Dict[str, str], record_id: str, allow_acme: bool = False) -> Dict[str, Any]:
    from aliyunsdkalidns.request.v20150109.DeleteDomainRecordRequest import DeleteDomainRecordRequest

    existing = get_record(credentials, record_id)
    if existing.get("Locked"):
        raise ValueError("阿里云已锁定此记录，不能删除")
    if _is_acme_record(existing["RR"]) and not allow_acme:
        raise ValueError("操作证书验证记录需要二次确认")
    request = DeleteDomainRecordRequest()
    request.set_RecordId(record_id)
    _call(credentials, request)
    return existing
