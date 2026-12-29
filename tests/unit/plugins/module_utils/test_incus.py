# Copyright (c) Niklas Rehm (@NocDerEchte)
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later


from __future__ import annotations

import json
from collections.abc import Iterator
from email.message import Message
from unittest.mock import MagicMock, patch

import pytest

from ansible_collections.nocderechte.incus.plugins.module_utils import _incus

API_BASE_PATH = "/1.0/networks"
DEFAULT_REQUEST_HEADERS = {"Content-Type": "application/json"}
VALID_ENDPOINT_PREFIXES = ("unix:", "/", "http://", "https://")


@pytest.fixture
def mock_open_url() -> Iterator[MagicMock]:
    with patch.object(_incus, "open_url", autospec=True) as mock:
        yield mock


def make_response(
    payload: dict[str, object],
    headers: Message | None = None,
) -> MagicMock:
    response = MagicMock()
    response.read.return_value = json.dumps(payload).encode("utf-8")
    response.headers = headers
    return response


@pytest.mark.parametrize(
    "endpoint,expected_base_url,expected_socket_path",
    [
        ("unix:/var/lib/incus/unix.socket", "http://localhost", "/var/lib/incus/unix.socket"),
        ("/var/lib/incus/unix.socket", "http://localhost", "/var/lib/incus/unix.socket"),
        ("https://incus.example.com:8443", "https://incus.example.com:8443", None),
        ("https://incus.example.com", "https://incus.example.com", None),
        ("http://incus.example.com", "http://incus.example.com", None),
    ],
)
def test_endpoint_parse(
    mock_open_url: MagicMock, endpoint: str, expected_base_url: str, expected_socket_path: str | None
) -> None:
    mock_open_url.return_value = make_response({"type": "sync"})
    client = _incus.IncusClient(endpoint)

    client.do_request(API_BASE_PATH)

    mock_open_url.assert_called_once()
    kwargs = mock_open_url.call_args.kwargs
    assert kwargs["url"] == f"{expected_base_url}{API_BASE_PATH}"
    assert kwargs["unix_socket"] == expected_socket_path


@pytest.mark.parametrize(
    "endpoint",
    [
        "nix:/var/lib/incus/unix.socket",
        "htt://incus.example.com",
        "http:://incus.example.com",
        "http::///incus.example.com",
        "",
    ],
)
def test_invalid_endpoint_prefix_raises(endpoint: str) -> None:

    with pytest.raises(_incus.IncusClientException) as exc_info:
        _incus.IncusClient(endpoint)

    assert "must start with one of" in exc_info.value.msg
    assert endpoint in exc_info.value.msg


@pytest.mark.parametrize(
    "request_headers,expected_request_headers",
    [
        (
            {"If-Match": "a", "Authorization": "Bearer secret-token"},
            {"If-Match": "a", "Authorization": "Bearer secret-token", **DEFAULT_REQUEST_HEADERS},
        ),
        (
            {"If-Match": "a"},
            {"If-Match": "a", **DEFAULT_REQUEST_HEADERS},
        ),
        (
            None,
            DEFAULT_REQUEST_HEADERS,
        ),
    ],
)
def test_custom_headers_preserve_defaults(
    mock_open_url: MagicMock, request_headers: dict[str, str], expected_request_headers: dict[str, str]
) -> None:
    mock_open_url.return_value = make_response({"type": "sync"})
    client = _incus.IncusClient("unix:/var/lib/incus/unix.socket")

    client.do_request(API_BASE_PATH, request_headers=request_headers)

    mock_open_url.assert_called_once()
    assert mock_open_url.call_args.kwargs["headers"] == expected_request_headers


@pytest.mark.parametrize(
    "request_headers,expected_request_headers",
    [
        (
            {"Content-Type": "multipart/form-data"},
            {"Content-Type": "multipart/form-data"},
        ),
    ],
)
def test_override_header_defaults(
    mock_open_url: MagicMock, request_headers: dict[str, str], expected_request_headers: dict[str, str]
) -> None:
    mock_open_url.return_value = make_response({"type": "sync"})
    client = _incus.IncusClient("unix:/var/lib/incus/unix.socket")

    client.do_request(API_BASE_PATH, request_headers=request_headers)

    mock_open_url.assert_called_once()
    assert mock_open_url.call_args.kwargs["headers"] == expected_request_headers


@pytest.mark.parametrize(
    "method",
    [
        "GET",
        "POST",
        "PATCH",
        "PUT",
        "DELETE",
    ],
)
def test_request_method(mock_open_url: MagicMock, method: str) -> None:
    mock_open_url.return_value = make_response({"type": "sync"})
    client = _incus.IncusClient("unix:/var/lib/incus/unix.socket")

    client.do_request(API_BASE_PATH, method=method)

    mock_open_url.assert_called_once()
    assert mock_open_url.call_args.kwargs["method"] == method


def test_request_wraps_os_error(mock_open_url: MagicMock) -> None:
    error = OSError("connection failed")
    mock_open_url.side_effect = error
    client = _incus.IncusClient("unix:/var/lib/incus/unix.socket")

    with pytest.raises(_incus.IncusClientException) as exc_info:
        client.do_request(API_BASE_PATH, method="GET")

    assert "error" in exc_info.value.msg
    assert "GET" in exc_info.value.msg
    assert API_BASE_PATH in exc_info.value.msg

    assert exc_info.value.__cause__ is error
