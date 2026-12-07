"""
pyshortcuts
"""
import sys
from argparse import ArgumentParser, RawDescriptionHelpFormatter
from pathlib import Path

from .debugtimer import DebugTimer, debugtimer, isotime, sleep
from .gformat import gformat
from .passwords import check_password_rules, hash_password, test_password

from .utils import (bytes2str, fix_filename, fix_varname,
                    get_cwd,  get_homedir, get_pyexe,
                    ico_ext, mkdir, new_filename, pathname,
                    read_textfile, scut_ext, str2bytes,
                    strict_ascii, uname)

from .version import version as __version__

__all__ = ['DebugTimer', 'Shortcut', 'bytes2str', 'check_password_rules',
           'debugtimer', 'fix_filename', 'fix_varname',
           'get_cwd','get_homedir', 'get_pyexe', 'gformat',
           'hash_password', 'isotime', 'mkdir', 'new_filename',
           'pathname', 'read_textfile', 'scut_ext', 'sleep',
           'str2bytes', 'strict_ascii', 'test_password']

make_shortcut =  get_folders = None
if uname.startswith('lin'):
    from .linux import get_folders, make_shortcut
elif uname.startswith('darwin'):
    from .darwin import get_folders, make_shortcut
elif uname.startswith('win'):
    from .windows import get_folders, make_shortcut

# back compat
platform = uname

from .shortcut import Shortcut

try:
    import wx
    from .wxgui import ShortcutFrame
except ImportError:
    ShortcutFrame = None

def get_desktop(public=False):
    "get desktop folder, for back compatibility"
    return get_folders(public=public).desktop


def shortcut_cli():
    '''
    command-line interface to creating desktop shortcuts
    '''
    desc = 'create desktop and start menu shortcuts'

    parser = ArgumentParser(description=desc,
                            formatter_class=RawDescriptionHelpFormatter)


    parser.add_argument('-v', '--version', dest='version', action='store_true',
                        default=False, help='show version')

    parser.add_argument('-n', '--name', dest='name', default=None,
                        help='name for shortcut link')

    parser.add_argument('-i', '--icon', dest='icon', default=None,
                        help='name of icon file')

    parser.add_argument('-f', '--folder', dest='folder', default=None,
                        help='subfolder on desktop to put shortcut')

    parser.add_argument('-p', '--public', dest='public', action='store_true',
                        default=False, help='use public folders [False]')

    parser.add_argument('-e', '--executable', dest='exe', action='store_true',
                        default=None, help='name of executable to use (python)')

    parser.add_argument('-x', '--no-executable', dest='noexe', action='store_true',
                        default=False, help='use no implied executable [False]')

    parser.add_argument('-t', '--terminal', dest='terminal', action='store_true',
                        default=True, help='run script in a Terminal [True]')

    parser.add_argument('-g', '--gui', dest='gui', action='store_true',
                        default=False, help='run script as GUI, with no Terminal [False]')

    parser.add_argument('-d', '--desktop', dest='desktop', action='store_true',
                        default=True, help='create desktop shortcut [True]')

    parser.add_argument('-s', '--startmenu', dest='startmenu', action='store_true',
                        default=True, help='create Start Menu shortcut [True]')

    parser.add_argument('-a', '--macos_app', dest='macos_app', action='store_true',
                        default=False, help='add shortcut to /Applications folder (macOS only) [False]')

    parser.add_argument('-w', '--wxgui', dest='wxgui', action='store_true',
                        default=False, help='run GUI version of pyshortcut [False]')

    parser.add_argument('-b', '--bootstrap', dest='bootstrap', action='store_true',
                        default=False, help='make desktop shortcut to wxGUI')

    parser.add_argument('scriptname', nargs='?',
                        help='script name, including arguments')

    args = parser.parse_args()

    if args.version:
        print(f"pyshortcut {__version__}")

    if (args.wxgui or args.bootstrap) and ShortcutFrame is None:
        print("wxpython is required to run GUI")
        sys.exit()

    if args.bootstrap:
        bindir = 'bin'
        if uname.startswith('win'):
            bindir = 'Scripts'
        fpath = Path(__file__)
        icon = Path(fpath.parent, 'icons', f'ladder.{ico_ext[0]}'
                        ).resolve().as_posix()
        script = Path(sys.prefix, bindir, 'pyshortcut').as_posix()
        make_shortcut(f"{script} --wxgui",
                      name='PyShortcut',
                      terminal=False,
                      public=args.public,
                      icon=icon)

    elif args.wxgui:
        app = wx.App()
        ShortcutFrame().Show(True)
        app.MainLoop()

    else:
        if args.gui:
            args.terminal = False

        if args.scriptname is None:
            print("pyshortcut: must provide one script.  try 'pyshortcut -h'")
        else:
            icon = None
            if args.icon is not None:
                p_icon = Path(args.icon).resolve()
                if p_icon.exists():
                    icon = p_icon.resolve().as_posix()
                else:
                    parent = p_icon.parent
                    stem  = p_icon.stem
                    for ext in ico_ext:
                        x = Path(parent, f"{stem}.{ext}").absolute()
                        if x.exists():
                            icon = x.resolve().as_posix()

            kws = {'name': args.name,
                       'terminal': args.terminal,
                       'folder': args.folder,
                       'icon': icon,
                       'desktop': args.desktop,
                       'startmenu': args.startmenu,
                       'public': args.public,
                       'executable': args.exe,
                       'noexe': args.noexe}

            if uname.startswith('darwin'):
                kws['macos_app'] = args.macos_app

            make_shortcut(args.scriptname, **kws)
