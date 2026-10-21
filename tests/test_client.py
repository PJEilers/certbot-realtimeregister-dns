"""Tests for certbot_dns_realtimeregister._internal.client."""
import pytest
import requests_mock
from certbot import errors

from certbot_dns_realtimeregister._internal.client import RealtimeRegisterClient

API = "https://api.example.test"
ZONE_ID = 42
NAME = "_acme-challenge.example.com"
TOKEN = "validation-token"
EXISTING = {"name": "www.example.com", "type": "A", "content": "192.0.2.1", "ttl": 3600}


@pytest.fixture
def client():
    return RealtimeRegisterClient("key", API)


@pytest.fixture
def api():
    with requests_mock.Mocker() as m:
        m.get(f"{API}/v2/dns/zones", json={"entities": []})
        m.get(f"{API}/v2/dns/zones?name=example.com",
              json={"entities": [{"id": ZONE_ID, "name": "example.com"}]})
        m.post(f"{API}/v2/dns/zones/{ZONE_ID}/update", status_code=200)
        yield m


def zone(*records):
    return {"id": ZONE_ID, "records": list(records)}


def posted_records(api):
    return [r.json() for r in api.request_history if r.method == "POST"][-1]["records"]


def test_add_sends_auth_and_appends_record(client, api):
    api.get(f"{API}/v2/dns/zones/{ZONE_ID}", json=zone(EXISTING))

    client.add_txt_record("sub.example.com", NAME, TOKEN, 60)

    assert api.request_history[0].headers["Authorization"] == "ApiKey key"
    assert posted_records(api) == [
        EXISTING,
        {"name": NAME, "type": "TXT", "content": TOKEN, "ttl": 60},
    ]


def test_add_skips_duplicate(client, api):
    api.get(f"{API}/v2/dns/zones/{ZONE_ID}",
            json=zone({"name": NAME, "type": "TXT", "content": f'"{TOKEN}"', "ttl": 60}))

    client.add_txt_record("example.com", NAME, TOKEN, 60)

    assert not any(r.method == "POST" for r in api.request_history)


def test_add_zone_not_found(client, api):
    with pytest.raises(errors.PluginError, match="Unable to find"):
        client.add_txt_record("example.org", "_acme-challenge.example.org", TOKEN, 60)


def test_add_api_error(client, api):
    api.get(f"{API}/v2/dns/zones/{ZONE_ID}", json=zone())
    api.post(f"{API}/v2/dns/zones/{ZONE_ID}/update", status_code=400,
             json={"type": "DnsConfigurationException", "message": "bad record"})

    with pytest.raises(errors.PluginError, match="DnsConfigurationException: bad record"):
        client.add_txt_record("example.com", NAME, TOKEN, 60)


def test_del_removes_only_matching_record(client, api):
    other = {"name": NAME, "type": "TXT", "content": "other-token", "ttl": 60}
    api.get(f"{API}/v2/dns/zones/{ZONE_ID}",
            json=zone(EXISTING, other, {"name": NAME, "type": "TXT", "content": TOKEN, "ttl": 60}))

    client.del_txt_record("example.com", NAME, TOKEN)

    assert posted_records(api) == [EXISTING, other]


def test_del_swallows_errors(client, api):
    api.get(f"{API}/v2/dns/zones/{ZONE_ID}", status_code=500, text="boom")

    client.del_txt_record("example.com", NAME, TOKEN)  # does not raise
