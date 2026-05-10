from __future__ import annotations


def main(argv: list[str] | None = None) -> None:
    from .cli import main as cli_main

    cli_main(argv)


def __getattr__(name: str):
    if name == "app":
        from .cli import app

        return app
    raise AttributeError(name)


__all__ = ["main", "app"]
