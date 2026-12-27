"""Compatibility entry point for the modular holder build."""
from action_make_all import main
from working_readmes import main as make_readme


if __name__ == "__main__":
    from action_make_all import cli
    cli()
