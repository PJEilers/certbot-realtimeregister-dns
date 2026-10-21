"""Tests for certbot_dns_realtimeregister._internal.dns_realtimeregister."""
import sys
import unittest
from unittest import mock

import pytest
from certbot.compat import os
from certbot.plugins import dns_test_common
from certbot.plugins.dns_test_common import DOMAIN
from certbot.tests import util as test_util

API_KEY = "an-api-key"


class AuthenticatorTest(test_util.TempDirTestCase, dns_test_common.BaseAuthenticatorTest):

    def setUp(self):
        from certbot_dns_realtimeregister._internal.dns_realtimeregister import Authenticator

        super().setUp()

        path = os.path.join(self.tempdir, "file.ini")
        dns_test_common.write({"realtimeregister_api_key": API_KEY}, path)

        self.config = mock.MagicMock(realtimeregister_credentials=path,
                                     realtimeregister_propagation_seconds=0)
        self.auth = Authenticator(self.config, "realtimeregister")

        self.mock_client = mock.MagicMock()
        self.auth._get_client = mock.MagicMock(return_value=self.mock_client)

    @test_util.patch_display_util()
    def test_perform(self, unused_mock_get_utility):
        self.auth.perform([self.achall])

        expected = [mock.call.add_txt_record(DOMAIN, "_acme-challenge." + DOMAIN, mock.ANY, mock.ANY)]
        assert expected == self.mock_client.mock_calls

    def test_cleanup(self):
        self.auth._attempt_cleanup = True
        self.auth.cleanup([self.achall])

        expected = [mock.call.del_txt_record(DOMAIN, "_acme-challenge." + DOMAIN, mock.ANY)]
        assert expected == self.mock_client.mock_calls


if __name__ == "__main__":
    sys.exit(pytest.main(sys.argv[1:] + [__file__]))  # pragma: no cover
