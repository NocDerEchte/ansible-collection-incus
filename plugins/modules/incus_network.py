#!/usr/bin/python

from __future__ import annotations

from email.message import Message
from http import HTTPMethod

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

        self.STATE_MAP = {
            "present": self._state_present,
            "absent": self._state_absent,
        }

        self.client = IncusClient(self.url)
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
            self.client.do_request(f"{self.API_BASE_PATH}", method=HTTPMethod.POST, body_json=body_json)
        self.actions.append("create")

    def _delete_network(self) -> None:
        if not self.module.check_mode:
            self.client.do_request(f"{self.API_BASE_PATH}/{self.name}", method=HTTPMethod.DELETE)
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
                method=HTTPMethod.PATCH,
                body_json=body_json,
                request_headers=request_headers,
            )

        self.actions.append("update")

    def _state_present(self) -> None:

        current_network, headers = self._get_network_info()

        if current_network is None:
            self._create_network()
            new_network, _ = self._get_network_info()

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
            updated_network, _ = self._get_network_info()
            self.diff["before"] = current_network
            self.diff["after"] = updated_network

            return

    def _state_absent(self) -> None:
        current_network, _ = self._get_network_info()

        if current_network is None:
            return

        self._delete_network()
        updated_network, _ = self._get_network_info()

        self.diff["before"] = current_network
        self.diff["after"] = updated_network

    def run(self) -> None:
        try:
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
            "type": {
                "type": "str",
                "required": False,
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
