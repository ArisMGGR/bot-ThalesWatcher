"""login.build_session's TLS trust: the CA bundle is picked up on every scan."""
import os
import pathlib
import tempfile
import unittest
from unittest import mock

from General_Functions import login

URL = "https://thales.cs.unipi.gr/"


def effective_verify(session):
    """The `verify` requests will actually use for a request to eClass."""
    return session.merge_environment_settings(URL, {}, None, None, None)["verify"]


class BuildSessionTrustTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.bundle = pathlib.Path(tmp.name) / "eclass-ca-bundle.pem"
        for patcher in (mock.patch.object(login, "CA_BUNDLE", self.bundle),
                        mock.patch.dict(os.environ)):
            patcher.start()
            self.addCleanup(patcher.stop)
        os.environ.pop("REQUESTS_CA_BUNDLE", None)
        os.environ.pop("CURL_CA_BUNDLE", None)

    def test_without_a_bundle_the_default_roots_are_used(self):
        self.assertIs(effective_verify(login.build_session()), True)

    def test_bundle_built_after_start_up_is_used(self):
        # install-certs.sh run by hand while the service is running: the
        # environment was set at import time without it, the next scan uses it.
        self.assertIs(effective_verify(login.build_session()), True)
        self.bundle.write_text("bundle\n")
        self.assertEqual(effective_verify(login.build_session()), str(self.bundle))

    def test_requests_ca_bundle_you_set_yourself_wins(self):
        self.bundle.write_text("bundle\n")
        os.environ["REQUESTS_CA_BUNDLE"] = "/etc/corp/roots.pem"
        self.assertEqual(effective_verify(login.build_session()), "/etc/corp/roots.pem")


if __name__ == "__main__":
    unittest.main()
