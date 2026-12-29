import sys

if sys.argv[1:] == ["event"]:  # a Claude Code hook: skip loading everything else
    from .events import main
else:
    from .cli import main

main()
