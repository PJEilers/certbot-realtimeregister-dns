"""DNS Authenticator for Realtime Register."""
import logging
from typing import Any, Callable, Optional

from certbot import errors
from certbot.plugins import dns_common
from certbot.plugins.dns_common import CredentialsConfiguration

from certbot_dns_realtimeregister._internal.client import RealtimeRegisterClient

logger = logging.getLogger(__name__)

ACCOUNT_URL = "https://dm.realtimeregister.com/docs/api/access"


class Authenticator(dns_common.DNSAuthenticator):
    """DNS Authenticator for Realtime Register

    This Authenticator uses the Realtime Register API to fulfill a dns-01 challenge.
    """

    description = ("Obtain certificates using a DNS TXT record (if you are using "
                   "Realtime Register for DNS).")
    ttl = 60

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.credentials: Optional[CredentialsConfiguration] = None

    @classmethod
    def add_parser_arguments(cls, add: Callable[..., None],
                             default_propagation_seconds: int = 60) -> None:
        super().add_parser_arguments(add, default_propagation_seconds)
        add("credentials", help="Realtime Register credentials INI file.")

    def more_info(self) -> str:
        return ("This plugin configures a DNS TXT record to respond to a dns-01 "
                "challenge using the Realtime Register API.")

    def _setup_credentials(self) -> None:
        self.credentials = self._configure_credentials(
            "credentials",
            "Realtime Register credentials INI file",
            {"api-key": f"API key for the Realtime Register API, see {ACCOUNT_URL}"},
        )

    def _perform(self, domain: str, validation_name: str, validation: str) -> None:
        self._get_client().add_txt_record(domain, validation_name, validation, self.ttl)

    def _cleanup(self, domain: str, validation_name: str, validation: str) -> None:
        self._get_client().del_txt_record(domain, validation_name, validation)

    def _get_client(self) -> RealtimeRegisterClient:
        if not self.credentials:  # pragma: no cover
            raise errors.Error("Plugin has not been prepared.")
        return RealtimeRegisterClient(
            self.credentials.conf("api-key"),
            self.credentials.conf("api-url"),
        )
