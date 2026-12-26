# Copyright (c) Niklas Rehm (@NocDerEchte)
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later


project = "nocderechte.incus"
copyright = "Niklas Rehm (@NocDerEchte)"

title = "nocderechte.incus Ansible Collection"
html_short_title = "nocderechte.incus"

extensions = ["sphinx.ext.autodoc", "sphinx.ext.intersphinx", "sphinx_antsibull_ext"]

pygments_style = "ansible"

highlight_language = "YAML+Jinja"

html_theme = "sphinx_ansible_theme"
html_show_sphinx = False

display_version = False

html_use_smartypants = True
html_use_modindex = False
html_use_index = False
html_copy_source = False

intersphinx_mapping = {
    "python3": ("https://docs.python.org/3/", None),
    "ansible_devel": ("https://docs.ansible.com/projects/ansible/devel/", None),
}

default_role = "any"

nitpicky = True
