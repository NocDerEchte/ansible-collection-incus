# Copyright (c) Niklas Rehm (@NocDerEchte)
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later


from __future__ import annotations

import json
from email.message import Message
from urllib.error import HTTPError

from ansible.module_utils.urls import open_url


class IncusClientException(Exception):
    def __init__(self, msg: str, **kwargs: object) -> None:
        self.msg = msg
        self.kwargs = kwargs


class IncusClient:
    VALID_ENDPOINT_PREFIXES = ("unix:", "/", "http://", "https://")

    def __init__(
        self,
        url: str,
        client_key: str | None = None,
        client_cert: str | None = None,
        validate_certs: bool = True,
        ca_path: str | None = None,
    ):
        self._base_url: str
        self._socket_path: str | None

        if not url.startswith(self.VALID_ENDPOINT_PREFIXES):
            raise IncusClientException(
                msg=f"error initializing IncusClient. 'url' must start with one of {self.VALID_ENDPOINT_PREFIXES}, got {url}"
            )

        if url.startswith(("unix:", "/")):
            self._base_url = "http://localhost"
            self._socket_path = url.removeprefix("unix:")
        else:
            self._base_url = url.rstrip("/")
            self._socket_path = None

        self.client_key = client_key
        self.client_cert = client_cert
        self.validate_certs = validate_certs
        self.ca_path = ca_path

    def do_request(
        self,
        path: str,
        method: str = "GET",
        body_json: dict[str, object] | None = None,
        ok_error_codes: list[int] | None = None,
        request_headers: dict[str, str] | None = None,
    ) -> tuple[dict[str, object], Message]:
        request_url = f"{self._base_url}/{path.lstrip('/')}"
        data = json.dumps(body_json).encode("utf-8") if body_json is not None else None

        headers = {
            "Content-Type": "application/json",
            **(request_headers or {}),
        }

        try:
            try:
                response = open_url(
                    url=request_url,
                    unix_socket=self._socket_path,
                    method=method,
                    headers=headers,
                    data=data,
                    client_key=self.client_key,
                    client_cert=self.client_cert,
                    validate_certs=self.validate_certs,
                    ca_path=self.ca_path,
                )
            except HTTPError as e:
                response = e

            response_data = response.read()
            response_json = json.loads(response_data)
            response_headers = response.headers if response.headers is not None else Message()

            response_type = response_json.get("type", None)

            if response_type == "error":
                if ok_error_codes is not None and response_json["error_code"] in ok_error_codes:
                    return response_json, response_headers
                raise IncusClientException(msg=response_json["error"])
            return response_json, response_headers

        except OSError as e:
            raise IncusClientException(msg=f"error communicating with Incus server: {method} {path}: {e}") from e
