import argparse
import json
from pathlib import Path

from arch_diagram.icons import list_icons, providers
from arch_diagram.models import DiagramSpec
from arch_diagram.renderer import render


def main():
    parser = argparse.ArgumentParser(description="Render a cloud architecture diagram")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("providers", help="List icon providers")
    icons = subparsers.add_parser("icons", help="List provider icons")
    icons.add_argument("provider")
    icons.add_argument("--query", default="")
    icons.add_argument("--limit", type=int, default=100)
    generate = subparsers.add_parser("render", help="Render a JSON diagram specification")
    generate.add_argument("spec", type=Path)
    generate.add_argument("--subdir", default="")
    generate.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if args.command == "providers":
        print(json.dumps(providers(), indent=2))
    elif args.command == "icons":
        print(json.dumps([icon.model_dump() for icon in list_icons(args.provider, args.query, args.limit)], indent=2))
    else:
        spec = DiagramSpec.model_validate_json(args.spec.read_text(encoding="utf-8"))
        print(render(spec, args.subdir, args.overwrite).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
