#
# Copyright (C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# Licensed under the MIT License.
#
"""The host unit test must distinguish no plugins from non-sample plugins.

Run: python3 test/unit/test_static_plugins_selection.py -v
"""

from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class StaticPluginSelectionTests(unittest.TestCase):
    def test_actual_cmake_selection_flags(self):
        cmake = shutil.which("cmake")
        if not cmake:
            self.skipTest("CMake not installed")
        source = (ROOT / "test/plugin/CMakeLists.txt").read_text()
        selection = source.split("# Tell the test whether", 1)[1]
        selection = selection.split("\n", 1)[1].split("set_target_properties", 1)[0]
        for plugins, count, sample in (
            ("", 0, 0),
            ("sample", 1, 1),
            ("external", 1, 0),
            ("sample;external", 2, 1),
        ):
            with (
                self.subTest(plugins=plugins),
                tempfile.TemporaryDirectory(
                    prefix="static-plugin-selection-",
                    dir="/tmp" if os.name == "posix" else None,
                ) as temp,
            ):
                directory = Path(temp)
                (directory / "main.c").write_text("int main(void) { return 0; }\n")
                (
                    directory / "CMakeLists.txt"
                ).write_text(f'''cmake_minimum_required(VERSION 3.21)
project(selection C)
add_executable(test_static_plugins main.c)
set(HIPDNN_EP_COMPILER_PLUGINS "{plugins}")
{selection}
get_target_property(definitions test_static_plugins COMPILE_DEFINITIONS)
file(WRITE "${{CMAKE_BINARY_DIR}}/definitions.txt" "${{definitions}}")
''')
                subprocess.run(
                    [cmake, "-S", str(directory), "-B", str(directory / "build")],
                    check=True,
                    capture_output=True,
                )
                definitions = (
                    (directory / "build/definitions.txt").read_text().split(";")
                )
                self.assertIn(f"HIP_EP_EXPECT_PLUGIN_COUNT={count}", definitions)
                self.assertIn(f"HIP_EP_EXPECT_SAMPLE={sample}", definitions)


if __name__ == "__main__":
    unittest.main()
