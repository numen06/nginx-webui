"""Admin-only management of the configured Alibaba Cloud DNS zone."""

import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import User, require_admin
from app.database import get_db
from app.utils.audit import create_audit_log, get_client_ip
from app.utils.aliyun_dns import load_credentials
from app.utils import aliyun_dns_records as dns


router = APIRouter(prefix="/api/aliyun-dns/records", tags=["aliyun-dns-records"])


class DnsRecordInput(BaseModel):
    rr: str = Field(min_length=1, max_length=253)
    type: str = Field(min_length=1, max_length=10)
    value: str = Field(min_length=1, max_length=2048)
    ttl: int = Field(default=600, ge=60, le=86400)
    priority: int = Field(default=10, ge=1, le=50)
    line: str = Field(default="default", min_length=1, max_length=50)
    confirm_acme: bool = False


def _credentials():
    credentials = load_credentials()
    if not credentials:
        raise HTTPException(status_code=400, detail="请先在证书 DNS 配置中保存阿里云凭据")
    return credentials


def _bad_request(exc: Exception) -> HTTPException:
    if isinstance(exc, HTTPException):
        return exc
    if isinstance(exc, ValueError):
        return HTTPException(status_code=400, detail=str(exc))
    return HTTPException(status_code=502, detail="阿里云 DNS API 调用失败，请检查凭据权限和解析记录")


@router.get("")
async def list_dns_records(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_admin),
):
    try:
        credentials = load_credentials()
        if not credentials:
            return {"zone": "", "records": [], "total": 0}
        return await asyncio.to_thread(dns.list_records, credentials, page, page_size)
    except Exception as exc:
        raise _bad_request(exc) from exc


@router.post("")
async def create_dns_record(
    body: DnsRecordInput,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    data = body.model_dump()
    data["rr"] = data["rr"].strip()
    data["type"] = data["type"].strip().upper()
    data["value"] = data["value"].strip()
    try:
        record_id = await asyncio.to_thread(dns.add_record, _credentials(), data, body.confirm_acme)
    except Exception as exc:
        raise _bad_request(exc) from exc
    create_audit_log(db=db, user_id=current_user.id, username=current_user.username,
                     action="aliyun_dns_record_create", target=record_id,
                     details={"rr": data["rr"], "type": data["type"], "acme_confirmed": body.confirm_acme},
                     ip_address=get_client_ip(request))
    return {"success": True, "record_id": record_id}


@router.put("/{record_id}")
async def edit_dns_record(
    record_id: str,
    body: DnsRecordInput,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    data = body.model_dump()
    data["rr"] = data["rr"].strip()
    data["type"] = data["type"].strip().upper()
    data["value"] = data["value"].strip()
    try:
        await asyncio.to_thread(dns.update_record, _credentials(), record_id, data, body.confirm_acme)
    except Exception as exc:
        raise _bad_request(exc) from exc
    create_audit_log(db=db, user_id=current_user.id, username=current_user.username,
                     action="aliyun_dns_record_update", target=record_id,
                     details={"rr": data["rr"], "type": data["type"], "acme_confirmed": body.confirm_acme},
                     ip_address=get_client_ip(request))
    return {"success": True}


@router.delete("/{record_id}")
async def remove_dns_record(
    record_id: str,
    request: Request,
    confirm_acme: bool = Query(default=False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        existing = await asyncio.to_thread(dns.delete_record, _credentials(), record_id, confirm_acme)
    except Exception as exc:
        raise _bad_request(exc) from exc
    create_audit_log(db=db, user_id=current_user.id, username=current_user.username,
                     action="aliyun_dns_record_delete", target=record_id,
                     details={"rr": existing["RR"], "type": existing["Type"], "acme_confirmed": confirm_acme},
                     ip_address=get_client_ip(request))
    return {"success": True}
