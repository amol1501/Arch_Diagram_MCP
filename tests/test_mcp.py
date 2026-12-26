import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class McpTests(unittest.TestCase):
    def test_stdio_renders_an_editable_diagram(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                environment = dict(os.environ, ARCH_DIAGRAM_OUTPUT_DIR=directory)
                params = StdioServerParameters(command=sys.executable, args=["-m", "arch_diagram"], env=environment)
                async with stdio_client(params) as (read, write):
                    async with ClientSession(read, write) as session:
                        await session.initialize()
                        tools = await session.list_tools()
                        self.assertIn("render_diagram", [tool.name for tool in tools.tools])
                        result = await session.call_tool("render_diagram", {
                            "spec": {
                                "name": "MCP Test",
                                "nodes": [{"id": "vm", "label": "VM", "icon": "azure.compute.VM"}],
                            },
                        })
                        self.assertFalse(result.isError)
                        self.assertTrue((Path(directory) / "mcp-test" / "diagram.drawio").is_file())

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
