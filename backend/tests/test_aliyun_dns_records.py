import json
import unittest
from unittest.mock import patch

from app.utils import aliyun_dns_records as dns


CREDS = {"zone": "example.com", "access_key_id": "id", "access_key_secret": "secret"}
RECORD = {"rr": "www", "type": "A", "value": "192.0.2.1", "ttl": 600, "priority": 10, "line": "default"}


class FakeClient:
    def __init__(self, domain="example.com", rr="www", locked=False):
        self.domain = domain
        self.rr = rr
        self.locked = locked
        self.actions = []

    def do_action_with_exception(self, request):
        name = type(request).__name__
        self.actions.append(name)
        if name == "DescribeDomainRecordInfoRequest":
            return json.dumps({"DomainName": self.domain, "RR": self.rr, "Type": "A", "Value": "192.0.2.1", "TTL": 600, "Locked": self.locked})
        if name == "DescribeDomainRecordsRequest":
            return json.dumps({"TotalCount": 1, "DomainRecords": {"Record": [{"RecordId": "123", "RR": self.rr}]}})
        return json.dumps({"RecordId": "123"})


class AliyunDnsRecordTests(unittest.TestCase):
    def test_list_and_add_use_configured_zone(self):
        client = FakeClient()
        with patch.object(dns, "_client", return_value=client):
            result = dns.list_records(CREDS)
            record_id = dns.add_record(CREDS, RECORD)
        self.assertEqual(result["zone"], "example.com")
        self.assertEqual(result["total"], 1)
        self.assertEqual(record_id, "123")
        self.assertEqual(client.actions, ["DescribeDomainRecordsRequest", "AddDomainRecordRequest"])

    def test_foreign_zone_record_cannot_be_changed(self):
        client = FakeClient(domain="other.example")
        with patch.object(dns, "_client", return_value=client):
            with self.assertRaisesRegex(ValueError, "不属于当前"):
                dns.update_record(CREDS, "123", RECORD)
            with self.assertRaisesRegex(ValueError, "不属于当前"):
                dns.delete_record(CREDS, "123")
        self.assertEqual(client.actions, ["DescribeDomainRecordInfoRequest"] * 2)

    def test_update_and_delete_check_record_then_change_it(self):
        client = FakeClient()
        with patch.object(dns, "_client", return_value=client):
            dns.update_record(CREDS, "123", {**RECORD, "value": "192.0.2.2"})
            deleted = dns.delete_record(CREDS, "123")
        self.assertEqual(deleted["RR"], "www")
        self.assertEqual(client.actions, [
            "DescribeDomainRecordInfoRequest", "UpdateDomainRecordRequest",
            "DescribeDomainRecordInfoRequest", "DeleteDomainRecordRequest",
        ])

    def test_acme_records_require_confirmation(self):
        client = FakeClient(rr="_acme-challenge")
        with patch.object(dns, "_client", return_value=client):
            with self.assertRaisesRegex(ValueError, "证书验证记录"):
                dns.update_record(CREDS, "123", RECORD)
            with self.assertRaisesRegex(ValueError, "证书验证记录"):
                dns.delete_record(CREDS, "123")
            with self.assertRaisesRegex(ValueError, "证书验证记录"):
                dns.add_record(CREDS, {**RECORD, "rr": "_acme-challenge.www"})
        self.assertEqual(client.actions, ["DescribeDomainRecordInfoRequest"] * 2)

    def test_confirmed_acme_records_can_be_added_updated_and_deleted(self):
        client = FakeClient(rr="_acme-challenge")
        acme = {**RECORD, "rr": "_acme-challenge", "type": "TXT", "value": "verification-token"}
        with patch.object(dns, "_client", return_value=client):
            self.assertEqual(dns.add_record(CREDS, acme, allow_acme=True), "123")
            dns.update_record(CREDS, "123", acme, allow_acme=True)
            deleted = dns.delete_record(CREDS, "123", allow_acme=True)
        self.assertEqual(deleted["RR"], "_acme-challenge")
        self.assertEqual(client.actions, [
            "AddDomainRecordRequest",
            "DescribeDomainRecordInfoRequest", "UpdateDomainRecordRequest",
            "DescribeDomainRecordInfoRequest", "DeleteDomainRecordRequest",
        ])

    def test_locked_records_cannot_be_changed(self):
        client = FakeClient(locked=True)
        with patch.object(dns, "_client", return_value=client):
            with self.assertRaisesRegex(ValueError, "锁定"):
                dns.update_record(CREDS, "123", RECORD)
            with self.assertRaisesRegex(ValueError, "锁定"):
                dns.delete_record(CREDS, "123")
        self.assertEqual(client.actions, ["DescribeDomainRecordInfoRequest"] * 2)


if __name__ == "__main__":
    unittest.main()
