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
