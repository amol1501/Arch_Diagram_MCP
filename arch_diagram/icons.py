import importlib
import inspect
import pkgutil
from functools import lru_cache

import diagrams
from diagrams import Node

from arch_diagram.models import IconInfo


def providers() -> list[str]:
    return sorted(
        module.name
        for module in pkgutil.iter_modules(diagrams.__path__)
        if module.ispkg and not module.name.startswith("_") and module.name not in {"base", "cli", "custom"}
    )


@lru_cache(maxsize=None)
def _icons(provider: str) -> tuple[IconInfo, ...]:
    if provider not in providers():
        raise ValueError(f"Unknown provider: {provider}. Use list_providers.")
    package = importlib.import_module(f"diagrams.{provider}")
    icons = []
    for module in pkgutil.iter_modules(package.__path__):
        if module.name.startswith("_"):
            continue
        category = importlib.import_module(f"diagrams.{provider}.{module.name}")
        for name, value in inspect.getmembers(category, inspect.isclass):
            if (
                value is Node
                or not issubclass(value, Node)
                or value.__module__ != category.__name__
            ):
                continue
            icons.append(
                IconInfo(path=f"{provider}.{module.name}.{name}", provider=provider, category=module.name, name=name)
            )
    return tuple(sorted(icons, key=lambda icon: icon.path))


def list_icons(provider: str, query: str = "", limit: int = 100) -> list[IconInfo]:
    if not 1 <= limit <= 500:
        raise ValueError("limit must be between 1 and 500")
    provider = provider.lower()
    query = query.strip().lower()
    icons = _icons(provider)
    return [icon for icon in icons if not query or query in icon.path.lower()][:limit]


def resolve_icon(path: str) -> type[Node]:
    parts = path.split(".")
    if len(parts) != 3 or parts[0].lower() not in providers() or any(not part.isidentifier() for part in parts):
        raise ValueError(f"Invalid diagrams icon path: {path}")
    icon = next((icon for icon in _icons(parts[0].lower()) if icon.path.casefold() == path.casefold()), None)
    if icon is None:
        raise ValueError(f"Unknown diagrams icon: {path}. Use list_icons.")
    parts = icon.path.split(".")
    module = importlib.import_module(f"diagrams.{parts[0]}.{parts[1]}")
    return getattr(module, parts[2])
