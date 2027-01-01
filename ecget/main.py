# Copyright 2014 – present by Doug Latornell and The University of British Columbia
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# SPDX-License-Identifier: Apache-2.0

"""ECget application.

Get Environment Canada weather & hydrometric data.

This module is connected to the `ecget` command via a scripts
entry point in pyproject.toml.
"""

import importlib.metadata
import sys

import cliff.app
import cliff.commandmanager

__all__ = [
    "ECgetApp",
    "main",
]


class ECgetApp(cliff.app.App):
    def __init__(self):
        pkg_metadata = importlib.metadata.metadata("ECget")
        super().__init__(
            description=pkg_metadata["Summary"],
            version=pkg_metadata["Version"],
            command_manager=cliff.commandmanager.CommandManager("ecget.app"),
        )


def main(argv=sys.argv[1:]):
    app = ECgetApp()
    return app.run(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
