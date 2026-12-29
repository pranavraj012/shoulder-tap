import sys

if sys.argv[1:] == ["event"]:  # a Claude Code hook: skip loading everything else
    from .events import main
elif sys.argv[1:2] == ["_bubble"]:
    from functools import partial
    from .bubble import main
    main = partial(main, *sys.argv[2:])
else:
    from .cli import main

main()
