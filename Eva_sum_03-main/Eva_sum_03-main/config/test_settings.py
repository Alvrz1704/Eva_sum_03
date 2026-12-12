"""Comprueba la configuración sin leer las credenciales locales del desarrollador."""

import os
import runpy
import secrets
from pathlib import Path
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase


def read_settings(local=None, **variables):
    with (
        patch.dict(os.environ, variables, clear=True),
        patch("dotenv.dotenv_values", return_value=local or {}),
    ):
        return runpy.run_path(str(Path(__file__).with_name("settings.py")))


class EnvironmentTests(SimpleTestCase):
    def setUp(self):
        self.production = {
            "SECRET_KEY": secrets.token_urlsafe(64),
            "ALLOWED_HOSTS": "juegos.example.org",
        }

    def test_missing_or_weak_secret_fails(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "SECRET_KEY"):
            read_settings(DEBUG="true")
        with self.assertRaisesMessage(ImproperlyConfigured, "SECRET_KEY"):
            read_settings(**(self.production | {"SECRET_KEY": "x" * 60}))

    def test_production_defaults_to_https_without_debug(self):
        config = read_settings(**self.production)
        self.assertFalse(config["DEBUG"])
        self.assertTrue(config["SECURE_SSL_REDIRECT"])
        self.assertTrue(config["CSRF_COOKIE_SECURE"])
        self.assertTrue(config["SESSION_COOKIE_SECURE"])
        self.assertGreater(config["SECURE_HSTS_SECONDS"], 0)
        self.assertFalse(config["SECURE_HSTS_PRELOAD"])
        self.assertFalse(config["SECURE_HSTS_INCLUDE_SUBDOMAINS"])

    def test_hsts_preload_requires_explicit_subdomain_support(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "subdominios"):
            read_settings(**self.production, SECURE_HSTS_PRELOAD="true")
        config = read_settings(
            **self.production,
            SECURE_HSTS_INCLUDE_SUBDOMAINS="true",
            SECURE_HSTS_PRELOAD="true",
        )
        self.assertGreaterEqual(config["SECURE_HSTS_SECONDS"], 31_536_000)

    def test_wildcard_or_empty_hosts_are_rejected(self):
        for hosts in ("*", "juegos.example.org,*", "", " , "):
            with self.subTest(hosts=hosts):
                with self.assertRaisesMessage(ImproperlyConfigured, "ALLOWED_HOSTS"):
                    read_settings(**(self.production | {"ALLOWED_HOSTS": hosts}))

    def test_process_variables_override_file_and_lists_are_trimmed(self):
        config = read_settings(
            local={"DEBUG": "True", "ALLOWED_HOSTS": "localhost"},
            **self.production,
            DEBUG="0",
            CSRF_TRUSTED_ORIGINS=" https://juegos.example.org, , https://app.example.org ",
        )
        self.assertFalse(config["DEBUG"])
        self.assertEqual(config["ALLOWED_HOSTS"], ["juegos.example.org"])
        self.assertEqual(
            config["CSRF_TRUSTED_ORIGINS"],
            ["https://juegos.example.org", "https://app.example.org"],
        )

    def test_non_boolean_debug_value_does_not_activate_debug(self):
        self.assertFalse(read_settings(**self.production, DEBUG="tools:*")["DEBUG"])
