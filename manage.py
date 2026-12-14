#!/usr/bin/env python
"""Point d'entrée des commandes Django DataPilot."""

import os
import sys


def main() -> None:
    """Transmet les arguments à Django avec les paramètres locaux par défaut."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
