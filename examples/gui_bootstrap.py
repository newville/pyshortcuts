#!/usr/bin/env python
import sys
from pathlib import Path

from pyshortcuts import __file__, make_shortcut, uname

bindir = 'Scripts' if uname.startswith('win') else 'bin'

script = Path(sys.prefix, bindir, 'pyshortcut').resolve().as_posix()


iconfile = 'ladder.icns' if uname=='darwin' else 'shovel.ico'
icon = Path(Path(__file__).parent, 'icons', iconfile).absolute().as_posix()

scut = make_shortcut(f"{script} --wxgui", name='PyShortcuts',
                      icon=icon, terminal=False)

print("pyshortcuts GUI: %s" % scut.target)
