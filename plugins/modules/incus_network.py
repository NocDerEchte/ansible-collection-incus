#!/usr/bin/python

import json
from http import HTTPMethod
from json import JSONDecodeError
from urllib.error import HTTPError, URLError

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.urls import open_url


class IncusNetworkManagement:
    def __init__(self, module: AnsibleModule) -> None:
        self.module = module

        self.url: str = self.module.params["url"]
        self.name: str = self.module.params["name"]
        self.state: str = self.module.params["state"]
        self.type: str = self.module.params["type"]
        self.config: dict[str, object] = self.module.params["config"]
        self.description = self.module.params["description"]

        self.url_base_path: str = "1.0/networks"

        self.STATE_MAP = {
            "present": self._state_present,
            "absent": self._state_absent,
            "present_check_mode": self._state_present_check_mode,
            "absent_check_mode": self._state_absent_check_mode,
        }

    def _do_request(
        self,
        url_path: str,
        method: HTTPMethod = HTTPMethod.GET,
        data: dict[str, object] | None = None,
        ok_response_codes: tuple[int, ...] = (200,),
    ) -> tuple[int, bytes]:
        is_socket: bool = self.url.startswith(("unix:", "/"))

        if is_socket:
            request_url: str = f"http://localhost/{url_path.lstrip('/')}"
        else:
            request_url: str = f"{self.url.rstrip('/')}/{url_path.lstrip('/')}"

        socket_path: str | None = self.url.removeprefix("unix:") if is_socket else None
        body = json.dumps(data).encode("utf-8") if data is not None else None

        try:
            with open_url(
                url=request_url,
                unix_socket=socket_path,
                method=method.value,
                headers={"Content-Type": "application/json"},
                data=body,
            ) as response:
                status = response.getcode()
                response_body = response.read()
        except HTTPError as e:
            status = e.code
            response_body = e.read()
        except (URLError, OSError) as e:
            self.module.fail_json(msg=f"Error communicating with Incus: {e}")

        if status not in ok_response_codes:
            self.module.fail_json(
                msg="Error communicating with Incus",
                status_code=status,
                response=response_body.decode("utf-8", errors="replace"),
            )

        return status, response_body

    def _get_network_info(self) -> dict[str, object] | None:
        code, body = self._do_request(
            f"{self.url_base_path}/{self.name}",
            ok_response_codes=(200, 404),
        )

        try:
            return json.loads(body)["metadata"] if code == 200 else None
        except JSONDecodeError as e:
            self.module.fail_json(msg=f"Error decoding response from Incus API : {e}")

    def _create_network(self) -> dict[str, object]:
        data = {
            "name": self.name,
            "type": self.type,
            "config": self.config,
            "description": self.description,
        }

        _, body = self._do_request(f"{self.url_base_path}", ok_response_codes=(201,), method=HTTPMethod.POST, data=data)

        try:
            return json.loads(body)
        except JSONDecodeError as e:
            self.module.fail_json(msg=f"Error decoding response from Incus API : {e}")

    def _delete_network(self) -> dict[str, object]:
        _, body = self._do_request(f"{self.url_base_path}/{self.name}", method=HTTPMethod.DELETE)

        try:
            return json.loads(body)
        except JSONDecodeError as e:
            self.module.fail_json(msg=f"Error decoding response from Incus API : {e}")

    def _update_network(self) -> dict[str, object]:
        data = {
            "name": self.name,
            "type": self.type,
            "config": self.config,
            "description": self.description,
        }

        _, body = self._do_request(f"{self.url_base_path}/{self.name}", method=HTTPMethod.PUT, data=data)

        try:
            return json.loads(body)
        except JSONDecodeError as e:
            self.module.fail_json(msg=f"Error decoding response from Incus API : {e}")

    def _state_present(self) -> dict[str, object]:

        current_network = self._get_network_info()

        if current_network is None:
            self._create_network()
            new_network = self._get_network_info()
            return {"changed": True, "diff": {"before": current_network, "after": new_network}}

        if (
            current_network.get("config", {}) != self.config
            or current_network.get("description", "") != self.description
            or current_network.get("type", "") != self.type
        ):
            self._update_network()
            updated_network = self._get_network_info()
            return {"changed": True, "diff": {"before": current_network, "after": updated_network}}

        return {"changed": False, "diff": {"before": current_network, "after": current_network}}

    def _state_absent(self) -> dict[str, object]:
        current_network = self._get_network_info()

        if current_network is None:
            return {"changed": False, "diff": {"before": current_network, "after": current_network}}

        self._delete_network()
        updated_network = self._get_network_info()
        return {"changed": True, "diff": {"before": current_network, "after": updated_network}}

    def _state_present_check_mode(self) -> dict[str, object]:

        current_network = self._get_network_info()

        desired_network = {
            "name": self.name,
            "type": self.type,
            "config": self.config,
            "description": self.description,
        }
        if current_network is None:
            return {"changed": True, "diff": {"before": current_network, "after": desired_network}}

        if (
            current_network.get("config", {}) != self.config
            or current_network.get("description", "") != self.description
            or current_network.get("type", "") != self.type
        ):
            desired_network = {
                **current_network,
                "name": self.name,
                "type": self.type,
                "config": self.config,
                "description": self.description,
            }
            return {"changed": True, "diff": {"before": current_network, "after": desired_network}}

        return {"changed": False, "diff": {"before": current_network, "after": current_network}}

    def _state_absent_check_mode(self) -> dict[str, object]:
        current_network = self._get_network_info()

        if current_network is None:
            return {"changed": False, "diff": {"before": current_network, "after": None}}

        return {"changed": True, "diff": {"before": current_network, "after": None}}

    def run(self) -> None:

        if self.module.check_mode:
            func = self.STATE_MAP[f"{self.state}_check_mode"]
        else:
            func = self.STATE_MAP[self.state]

        result = func()
        self.module.exit_json(**result)


def main():
    empty_config: dict[str, object] = {}

    module_args = {
        "name": {
            "type": "str",
            "required": True,
        },
        "url": {
            "type": "str",
            "required": False,
            "default": "/var/lib/incus/unix.socket",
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
        "authentication": {
            "type": "bool",
            "required": False,
            "default": False,
        },
        "password": {
            "type": "str",
            "required": False,
        },
    }

    module: AnsibleModule = AnsibleModule(argument_spec=module_args, supports_check_mode=True)

    incus_network_management: IncusNetworkManagement = IncusNetworkManagement(module)

    incus_network_management.run()


if __name__ == "__main__":
    main()
