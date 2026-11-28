"""Output directory checks for the report builder."""

from __future__ import annotations

import os

PROTECTED_PREFIXES = (
    "/etc",
    "/usr",
    "/bin",
    "/sbin",
    "/lib",
    "/lib64",
    "/proc",
    "/sys",
    "/dev",
    "/boot",
    "/run",
    "/var/lib",
    "/var/log",
)


class PathError(Exception):
    """Raised for an unsafe output location."""


def resolve_output_dir(path):
    real = os.path.realpath(os.path.abspath(os.path.expanduser(path)))
    if not os.path.isdir(real):
        raise PathError("output directory is not a directory: " + path)
    for prefix in PROTECTED_PREFIXES:
        if real == prefix or real.startswith(prefix + os.sep):
            raise PathError("refusing to write under protected system path: " + prefix)
    return real
