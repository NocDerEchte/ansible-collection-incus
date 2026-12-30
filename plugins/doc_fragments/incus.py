# Copyright (c) Niklas Rehm (@NocDerEchte)
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later


class ModuleDocFragment:
    DOCUMENTATION = r"""
options:
  url:
    description:
      - URL or socket path for the Incus server.
      - Unix sockets use C(unix:/path), C(/path), or the default C(unix:/var/lib/incus/unix.socket).
      - Remote servers use C(http://) or C(https://) URLs.
    type: str
    default: unix:/var/lib/incus/unix.socket
  client_key:
    description:
      - The client certificate key file path.
      - If not specified, it defaults to C(${HOME}/.config/incus/client.key).
    type: path
  client_cert:
    description:
      - The client certificate file path.
      - If not specified, it defaults to C(${HOME}/.config/incus/client.crt).
    type: path
  validate_certs:
    description:
      - If set to V(true), skip tls verification.
    type: bool
    default: True
  ca_path:
    description:
      - Whether to verify the TLS certificate presented by the remote Incus server.
      - Set to V(false) to disable certificate verification; this is not recommended for production.
      - Use O(ca_path) to provide a CA certificate when the server certificate is not trusted by the system.
      - This option applies only to HTTPS connections.
    type: path
  state:
    description:
      - Whether the network should exist.
      - V(present) creates or updates the network.
      - V(absent) deletes the network if it exists.
    type: str
    default: present
    choices:
      - present
      - absent
    """
