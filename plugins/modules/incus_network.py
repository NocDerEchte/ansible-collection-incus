#!/usr/bin/python

# Copyright (c) Niklas Rehm (@NocDerEchte)
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later


from __future__ import annotations

DOCUMENTATION = r"""
module: incus_network
short_description: Create, update, and delete Incus networks
description:
  - Creates, updates, or removes an Incus network.
  - Network configuration keys depend on the selected network type.
version_added: "0.1.0"
author:
  - Niklas Rehm (@NocDerEchte)
attributes:
  check_mode:
    support: full
    description:
      - The module reports whether a change would occur without modifying the target.
  diff_mode:
    support: full
    description:
      - Returns the network state before and after the operation when available.
options:
  name:
    description:
      - Name of the Incus network to manage.
    type: str
    required: true
  type:
    description:
      - Type of the Incus network.
      - Cannot be changed for an existing network.
    type: str
    default: bridge
    choices:
      - bridge
      - ovn
      - macvlan
      - sriov
      - physical
  config:
    description:
      - Network configuration as an Incus key/value dictionary.
      - Supported keys depend on O(type).
      - Use the configuration keys documented for the selected network type.
    type: dict
    default: {}
  description:
    description:
      - Human-readable description of the Incus network.
    type: str
    default: ""
notes:
  - The module requires access to an Incus server through the local socket or an HTTP endpoint.
  - Configuration examples are not universal because supported keys differ between network types.
seealso:
  - name: Incus bridge network documentation
    description: Configuration reference for bridge networks.
    link: https://linuxcontainers.org/incus/docs/main/reference/network_bridge/
  - name: Incus OVN network documentation
    description: Configuration reference for OVN networks.
    link: https://linuxcontainers.org/incus/docs/main/reference/network_ovn/
  - name: Incus macvlan network documentation
    description: Configuration reference for macvlan networks.
    link: https://linuxcontainers.org/incus/docs/main/reference/network_macvlan/
  - name: Incus SR-IOV network documentation
    description: Configuration reference for SR-IOV networks.
    link: https://linuxcontainers.org/incus/docs/main/reference/network_sriov/
  - name: Incus physical network documentation
    description: Configuration reference for physical networks.
    link: https://linuxcontainers.org/incus/docs/main/reference/network_physical/
extends_documentation_fragment:
  - nocderechte.incus.incus.documentation
"""

RETURN = r"""
diff:
  description:
    - Network data before and after the operation.
    - The values are C(null) when no network data is available.
  returned: always
  type: dict
  contains:
    before:
      description: Network state before the operation.
      returned: When a network existed before the operation.
      type: dict
    after:
      description: Network state after the operation.
      returned: When network data could be retrieved after the operation.
      type: dict
"""

EXAMPLES = r"""
- name: Create a bridge network
  nocderechte.incus.incus_network:
    name: ansible-brnet
    type: bridge
    config:
      ipv4.address: 10.10.10.1/24
      ipv4.nat: "true"
    description: Managed by Ansible
    state: present

- name: Update only the network configuration
  nocderechte.incus.incus_network:
    name: ansible-brnet
    type: bridge
    config:
      ipv4.address: 10.20.0.1/24
    description: Managed by Ansible

- name: Remove a network
  nocderechte.incus.incus_network:
    name: ansible-brnet
    state: absent

- name: Manage a network through an HTTP endpoint
  nocderechte.incus.incus_network:
    url: https://incus.example.com:8443
    name: ansible-brnet
    type: bridge
    config:
      ipv4.address: 10.30.0.1/24
"""

import os
from email.message import Message

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.nocderechte.incus.plugins.module_utils._incus import IncusClient, IncusClientException


class IncusNetworkManagement:
    API_BASE_PATH: str = "1.0/networks"

    def __init__(self, module: AnsibleModule) -> None:
        self.module = module

        self.url: str = self.module.params["url"]
        self.name: str = self.module.params["name"]
        self.state: str = self.module.params["state"]
        self.type: str = self.module.params["type"]
        self.config: dict[str, object] = self.module.params["config"]
        self.description = self.module.params["description"]

        self.validate_certs = self.module.params["validate_certs"]
        self.ca_path = self.module.params["ca_path"]

        self.client_key = self.module.params["client_key"]
        if self.client_key is None:
            user_home = os.environ["HOME"]
            self.client_key = f"{user_home}/.config/incus/client.key"

        self.client_cert = self.module.params["client_cert"]
        if self.client_cert is None:
            user_home = os.environ["HOME"]
            self.client_cert = f"{user_home}/.config/incus/client.crt"

        self.STATE_MAP = {
            "present": self._state_present,
            "absent": self._state_absent,
        }

        self.actions = []
        self.diff = {"before": None, "after": None}

    def _get_network_info(self) -> tuple[dict[str, object] | None, Message]:
        response, headers = self.client.do_request(
            f"{self.API_BASE_PATH}/{self.name}",
            ok_error_codes=[404],
        )

        if response.get("type") == "error":
            return None, headers

        metadata = response.get("metadata")
        if not isinstance(metadata, dict):
            raise IncusClientException(msg="Invalid response from Incus server: metadata must be an object")

        return metadata, headers

    def _create_network(self) -> None:
        body_json = {
            "name": self.name,
            "type": self.type,
            "config": self.config,
            "description": self.description,
        }

        if not self.module.check_mode:
            self.client.do_request(f"{self.API_BASE_PATH}", method="POST", body_json=body_json)
        self.actions.append("create")

    def _delete_network(self) -> None:
        if not self.module.check_mode:
            self.client.do_request(f"{self.API_BASE_PATH}/{self.name}", method="DELETE")
        self.actions.append("delete")

    def _update_network(self, etag: str) -> None:
        body_json = {
            "name": self.name,
            "type": self.type,
            "config": self.config,
            "description": self.description,
        }

        request_headers = {"If-Match": etag}

        if not self.module.check_mode:
            self.client.do_request(
                f"{self.API_BASE_PATH}/{self.name}",
                method="PATCH",
                body_json=body_json,
                request_headers=request_headers,
            )

        self.actions.append("update")

    def _state_present(self) -> None:

        current_network, headers = self._get_network_info()

        if current_network is None:
            self._create_network()
            new_network, _headers = self._get_network_info()

            self.diff["after"] = new_network

            return

        etag = headers.get("ETag")
        if etag is None:
            raise IncusClientException("Invalid response from Incus server: expected 'ETag' in response headers")

        current_config = current_network.get("config")
        if not isinstance(current_config, dict):
            raise IncusClientException("Invalid response from Incus server: config must be an object")

        config_changed = any(
            key not in current_config or current_config[key] != value for key, value in self.config.items()
        )

        if (
            config_changed
            or current_network.get("description", "") != self.description
            or current_network.get("type", "") != self.type
        ):
            self._update_network(etag=etag)
            updated_network, _headers = self._get_network_info()
            self.diff["before"] = current_network
            self.diff["after"] = updated_network

            return

    def _state_absent(self) -> None:
        current_network, _headers = self._get_network_info()

        if current_network is None:
            return

        self._delete_network()
        updated_network, _headers = self._get_network_info()

        self.diff["before"] = current_network
        self.diff["after"] = updated_network

    def run(self) -> None:
        try:
            self.client = IncusClient(
                url=self.url,
                client_key=self.client_key,
                client_cert=self.client_cert,
                validate_certs=self.validate_certs,
                ca_path=self.ca_path,
            )

            func = self.STATE_MAP[self.state]

            func()

            state_changed = len(self.actions) > 0
            exit_params = {
                "changed": state_changed,
                "diff": self.diff,
            }
            self.module.exit_json(**exit_params)
        except IncusClientException as e:
            state_changed = len(self.actions) > 0
            fail_params = {"msg": e.msg, "changed": state_changed, "diff": self.diff}
            self.module.fail_json(**fail_params)


def main():
    empty_config: dict[str, object] = {}

    module: AnsibleModule = AnsibleModule(
        argument_spec={
            "name": {
                "type": "str",
                "required": True,
            },
            "url": {
                "type": "str",
                "required": False,
                "default": "unix:/var/lib/incus/unix.socket",
            },
            "client_key": {
                "type": "path",
                "required": False,
            },
            "client_cert": {
                "type": "path",
                "required": False,
            },
            "validate_certs": {
                "type": "bool",
                "default": True,
            },
            "ca_path": {
                "type": "path",
                "required": False,
            },
            "type": {
                "type": "str",
                "required": False,
                "choices": ["bridge", "ovn", "macvlan", "sriov", "physical"],
                "default": "bridge",
            },
            "config": {
                "type": "dict",
                "required": False,
                "default": empty_config,
            },
            "description": {
                "type": "str",
                "required": False,
                "default": "",
            },
            "state": {
                "type": "str",
                "required": False,
                "choices": ["present", "absent"],
                "default": "present",
            },
        },
        supports_check_mode=True,
    )

    incus_network_management: IncusNetworkManagement = IncusNetworkManagement(module)

    incus_network_management.run()


if __name__ == "__main__":
    main()
