# Ansible Collection: `nocderechte.incus`

An Ansible collection for managing [Incus](https://linuxcontainers.org/incus/) through Ansible.

## Table of Contents

- [Ansible Collection: `nocderechte.incus`](#ansible-collection-nocderechteincus)
  - [Table of Contents](#table-of-contents)
  - [Overview](#overview)
  - [Supported Versions](#supported-versions)
    - [Ansible compatibility](#ansible-compatibility)
    - [Incus compatibility](#incus-compatibility)
  - [Requirements](#requirements)
  - [Installation](#installation)
  - [How to Use](#how-to-use)
    - [Discover available plugins](#discover-available-plugins)
    - [Use plugins in playbooks](#use-plugins-in-playbooks)
  - [Plugin Documentation](#plugin-documentation)
  - [License](#license)

## Overview

`nocderechte.incus` provides Ansible plugins for automating the management of Incus environments.

The collection integrates Incus functionality into Ansible workflows and allows infrastructure to be managed through Ansible playbooks and inventory configurations.

## Supported Versions

This collection follows a rolling compatibility policy.

| Component      | Support policy                                                                 |
| -------------- | ------------------------------------------------------------------------------ |
| `ansible-core` | Latest three stable releases                                                   |
| Incus          | Latest two major lts releases                                                  |
| Python         | Based on the Python versions supported by the targeted `ansible-core` releases |

### Ansible compatibility

The primary compatibility target is the latest three stable `ansible-core` releases.

Compatibility with other releases is maintained on a best-effort basis, provided that doing so does not require disproportionate maintenance effort.

This includes Python compatibility constraints. For example, supporting older Python versions such as Python 3.9 is not guaranteed if doing so would introduce significant maintenance overhead.

### Incus compatibility

The collection targets the latest two major Incus releases.

Older Incus releases are not part of the supported compatibility contract.

The compatibility policy does not imply that every possible combination of Ansible, Python, and Incus versions is tested.

## Requirements

- Ansible Core installed on the control node.
- A supported Incus installation.
- The Incus CLI installed and configured on the systems executing the collection's Incus operations.
- Appropriate permissions to access and manage the Incus environment.

## Installation

Install the collection directly from GitHub:

```bash
ansible-galaxy collection install \
  git+https://github.com/NocDerEchte/ansible-collection-incus.git
```

Alternatively, declare the collection in a `requirements.yml` file:

```yaml
---
collections:
  - name: nocderechte.incus
    source: https://github.com/NocDerEchte/ansible-collection-incus.git
    type: git
```

Install the declared dependencies:

```bash
ansible-galaxy collection install -r requirements.yml
```

## How to Use

After installation, collection plugins are available through their fully qualified collection names (FQCNs).

### Discover available plugins

List the plugins provided by the collection:

```bash
ansible-doc -l nocderechte.incus
```

Inspect the documentation of an individual plugin:

```bash
ansible-doc nocderechte.incus.<plugin_name>
```

### Use plugins in playbooks

Reference collection plugins using their fully qualified names.

For example, the general structure of a playbook using a collection module is:

```yaml
---
- name: Manage Incus resources
  hosts: localhost
  connection: local
  gather_facts: false

  tasks:
    - name: Execute an Incus collection task
      nocderechte.incus.<module_name>:
        # Configure module parameters here.
```

Replace `<module_name>` and the parameters with an available module and its documented options.

Refer to the individual plugin documentation for supported parameters, examples, and return values.

## Plugin Documentation

The authoritative documentation for each plugin is provided through its Ansible documentation strings.

Use `ansible-doc` to inspect the available functionality and its supported options.

Source code and development information are available in the [GitHub repository](https://github.com/NocDerEchte/ansible-collection-incus).

## License

This collection is licensed under the **GNU General Public License v3.0 only (GPL-3.0-only)**.

See the [LICENSE](LICENSE) file for the complete license text.
