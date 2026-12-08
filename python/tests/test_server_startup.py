import unittest
from unittest.mock import patch

import design_forge
from design_forge import server


class ServerStartupTests(unittest.TestCase):
    def test_main_runs_server_once(self):
        with patch.object(server.mcp, "run", return_value=None) as run:
            server.main()
            run.assert_called_once_with()

    def test_package_exports_match_server_tools(self):
        for name in design_forge.__all__:
            with self.subTest(name=name):
                self.assertIs(getattr(design_forge, name), getattr(server, name))


if __name__ == "__main__":
    unittest.main()
