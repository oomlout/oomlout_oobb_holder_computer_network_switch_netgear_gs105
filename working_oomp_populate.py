"""Populate one parts_source folder per switch holder design."""
from working_populate import definitions
from oomp_populate_helper import build_oomp_id, write_extras


def main(**kwargs):
    parts = definitions(**kwargs)
    if len({build_oomp_id(record) for record in parts}) != len(parts):
        raise ValueError("Duplicate part ID")
    write_extras(parts)
    return parts


if __name__ == "__main__":
    main()
