"""Thin client for the Realtime Register DNS zone API."""
import logging
from typing import Any, Dict, List, Optional

import requests
from certbot import errors
from certbot.plugins import dns_common

logger = logging.getLogger(__name__)

DEFAULT_API_URL = "https://api.yoursrs.com"
TIMEOUT = 30


class RealtimeRegisterClient:
    """Adds and removes TXT records in Realtime Register DNS zones."""

    def __init__(self, api_key: str, api_url: Optional[str] = None) -> None:
        self.api_url = (api_url or DEFAULT_API_URL).rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"ApiKey {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        })

    def add_txt_record(self, domain: str, record_name: str, record_content: str,
                       record_ttl: int) -> None:
        """Add a TXT record to the zone that contains `domain`.

        :raises certbot.errors.PluginError: if the zone can't be found or updated
        """
        zone_id = self._find_zone_id(domain)
        records = self._get_records(zone_id)
        if any(self._matches(r, record_name, record_content) for r in records):
            logger.debug("TXT record %s already present in zone %s", record_name, zone_id)
            return
        records.append({
            "name": record_name,
            "type": "TXT",
            "content": record_content,
            "ttl": record_ttl,
        })
        self._update_records(zone_id, records)
        logger.debug("Added TXT record %s to zone %s", record_name, zone_id)

    def del_txt_record(self, domain: str, record_name: str, record_content: str) -> None:
        """Remove a TXT record from the zone that contains `domain`.

        Failures are logged rather than raised, since cleanup is best-effort.
        """
        try:
            zone_id = self._find_zone_id(domain)
            records = self._get_records(zone_id)
            remaining = [r for r in records if not self._matches(r, record_name, record_content)]
            if len(remaining) == len(records):
                logger.debug("TXT record %s not found in zone %s", record_name, zone_id)
                return
            self._update_records(zone_id, remaining)
            logger.debug("Removed TXT record %s from zone %s", record_name, zone_id)
        except errors.PluginError as e:
            logger.warning("Encountered error deleting TXT record: %s", e)

    def _find_zone_id(self, domain: str) -> int:
        for guess in dns_common.base_domain_name_guesses(domain):
            data = self._request("GET", "/v2/dns/zones", params={"name": guess})
            for zone in data.get("entities", []):
                if zone.get("name", "").rstrip(".").lower() == guess.lower():
                    logger.debug("Found zone %s (id %s) for %s", guess, zone["id"], domain)
                    return zone["id"]
        raise errors.PluginError(
            f"Unable to find a Realtime Register DNS zone for {domain}. "
            "Make sure the zone exists and the API key has access to it.")

    def _get_records(self, zone_id: int) -> List[Dict[str, Any]]:
        zone = self._request("GET", f"/v2/dns/zones/{zone_id}", params={"fields": "id,records"})
        return [self._clean_record(r) for r in zone.get("records") or []]

    def _update_records(self, zone_id: int, records: List[Dict[str, Any]]) -> None:
        self._request("POST", f"/v2/dns/zones/{zone_id}/update", json={"records": records})

    def _request(self, method: str, path: str, **kwargs: Any) -> Dict[str, Any]:
        url = self.api_url + path
        try:
            response = self.session.request(method, url, timeout=TIMEOUT, **kwargs)
        except requests.RequestException as e:
            raise errors.PluginError(f"Error communicating with Realtime Register API: {e}")
        if not response.ok:
            raise errors.PluginError(
                f"Realtime Register API returned {response.status_code} for "
                f"{method} {path}: {self._error_message(response)}")
        if not response.content:
            return {}
        try:
            return response.json()
        except ValueError:
            return {}

    @staticmethod
    def _error_message(response: requests.Response) -> str:
        try:
            body = response.json()
        except ValueError:
            return response.text or response.reason
        message = body.get("message") or response.reason
        if body.get("type"):
            message = f"{body['type']}: {message}"
        return message

    @staticmethod
    def _clean_record(record: Dict[str, Any]) -> Dict[str, Any]:
        # Only send fields the update endpoint accepts.
        return {k: record[k] for k in ("name", "type", "content", "ttl", "prio")
                if record.get(k) is not None}

    @staticmethod
    def _matches(record: Dict[str, Any], name: str, content: str) -> bool:
        return (record.get("type") == "TXT"
                and record.get("name", "").rstrip(".").lower() == name.rstrip(".").lower()
                and record.get("content", "").strip('"') == content)
