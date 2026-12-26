# Quickstart

Generate editable draw.io, PNG and SVG architecture diagrams from VS Code chat.

## 1. Prerequisites

- Git
- Python 3.10 or newer (`python3 --version`)
- Graphviz (`dot -V`): `brew install graphviz` on macOS,
  `sudo apt-get install graphviz` on Debian/Ubuntu
- VS Code with GitHub Copilot Chat

## 2. Clone and create the venv

```sh
git clone https://github.com/amol1501/Onesub.git
cd Onesub/Arch_Diagram
python3 -m venv .venv
.venv/bin/python -m pip install -e .
```

On Windows, use `.venv\Scripts\python` instead of `.venv/bin/python`, and change
`command` in `.vscode/mcp.json` to
`${workspaceFolder}/Arch_Diagram/.venv/Scripts/python.exe`.

## 3. Check the install

Run from `Arch_Diagram`:

```sh
.venv/bin/python -m unittest discover -s tests
.venv/bin/arch-diagram render examples/azure-three-tier.json
```

The diagram is written to `output/azure-three-tier/`. To render it again, add
`--overwrite`.

## 4. Use it in VS Code

1. Open the repository root (`Onesub`), not the `Arch_Diagram` folder.
2. Run **MCP: List Servers** from the Command Palette, select `arch-diagram`,
   then **Start Server**. Accept the trust prompt.
3. In Copilot Chat (Agent mode), ask:

   > Create an Azure three-tier architecture diagram using arch-diagram.

The server is configured in [`.vscode/mcp.json`](../.vscode/mcp.json), and the
[`arch-diagram` skill](../.github/skills/arch-diagram/SKILL.md) tells the agent
how to use it. Open `.drawio` results at <https://app.diagrams.net/>.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `Graphviz 'dot' was not found` | Install Graphviz, then restart VS Code |
| Server does not start | Check that `Arch_Diagram/.venv` exists, then view the server output from **MCP: List Servers** |
| `Output already exists` | Set `overwrite=true`, or use a different diagram name |
| Code changes have no effect | Restart the server |

See the [README](README.md) for the tools and the specification format.
