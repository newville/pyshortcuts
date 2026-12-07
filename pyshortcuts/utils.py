"""
utilities for pyshortcuts
"""
import io
import os
import sys
from pathlib import Path
from string import ascii_letters

import platformdirs
from charset_normalizer import from_bytes

# NOTE: ruff may suggest removing these, but other codes want these
#       to be importable as 'from pyshortcuts.utils import ...'
from .gformat import gformat
from .debugtimer import debugtimer, DebugTimer, isotime, sleep
from .passwords import hash_password, test_password, check_password_rules

try:
    from pwd import getpwnam
except ImportError:
    getpwnam = None


uname = "unknown"
scut_ext = "lnk"
ico_ext = ("ico",)

if sys.platform.startswith('lin'):
    uname = "linux"
    scut_ext = "desktop"
    ico_ext = ("ico", "png")
elif sys.platform.startswith('darwin'):
    uname = 'darwin'
    scut_ext = "app"
    ico_ext = ("icns",)
elif sys.platform.startswith('win')  or os.name.startswith('nt'):
    uname = "win"
    scut_ext = "lnk"
    ico_ext = ("ico",)

def get_pyexe():
    "python executable"
    return Path(sys.executable).as_posix()

def get_homedir(public=False):
    """determine home directory
    with 'public=True', returns the Public Share folder
    """
    # for Unixes, allow for sudo case
    susername = os.environ.get("SUDO_USER", None)
    if susername is not None and getpwnam is not None:
        return Path(getpwnam(susername).pw_dir).resolve().as_posix()

    homedir = Path.home()
    if public:
        homedir = platformdirs.user_publicshare_path()

    # For Windows, ask for parent of Roaming 'Application Data' directory
    if homedir is None and os.name == 'nt':
        try:
            from win32com.shell import shell, shellcon
            homedir = Path(shell.SHGetFolderPath(0, shellcon.CSIDL_APPDATA, 0, 0))
        except ImportError:
            pass

    # try the HOME environmental variable
    if homedir is  None:
        test = os.path.expandvars('$HOME')
        if test not in (None, '$HOME'):
            homedir = Path(test)

    # finally, use current folder
    if homedir is None:
        homedir = Path('.')
    return homedir.resolve().as_posix()

def get_cwd():
    """get current working directory
    Note: os.getcwd() can fail with permission error.

    when that happens, this changes to the users `HOME` directory
    and returns that directory so that it always returns an existing
    and readable directory.
    """
    try:
        return Path.cwd().as_posix()
    except OSError:
        home = get_homedir()
        os.chdir(home)
        return home

def mkdir(name, mode=0o775):
    """create directory (and any intermediate subdirectories)

    Arguments
    ----------
    mode : permission mask to use for creating directory (default=0775)
    """
    path = Path(name)
    if path.exists():
        if path.is_dir():
            os.chmod(name, mode)
        else:
            raise FileExistsError(f"'{name}' is an existing file")
    else:
        os.makedirs(name, mode=mode)

BAD_FILECHARS = ';~,`!%$@$&^?*#:"/|\'\\\t\r\n(){}[]<>'
GOOD_FILECHARS = '_'*len(BAD_FILECHARS)
TRANS_FILE = str.maketrans(BAD_FILECHARS, GOOD_FILECHARS)

def fix_filename(filename, allow_spaces=False):
    """
    fix string to be a 'good' filename, with very few special
    characters and (optionally) no more than 1 '.'.

    More restrictive than most OSes, but avoids hard-to-deal with filenames

    argument `allow_spaces` [default is False] allows spaces in filenames.
    """
    fname = str(filename).translate(TRANS_FILE)
    if not allow_spaces:
        fname = fname.replace(' ', '_')
    if fname.count('.') > 1:
        words = fname.split('.')
        ext = words.pop()
        fname = f"{'_'.join(words)}.{ext}"
    while '__' in fname:
        fname = fname.replace('__', '_')
    return fname


def fix_varname(varname):
    """fix string to be a 'good' variable name."""
    vname = fix_filename(varname, allow_spaces=False)
    if vname[0] not in (ascii_letters+'_'):
        vname = f'_{vname}'
    for c in '=+-.':
        vname = vname.replace(c, '_')
    while '__' in vname:
        vname = vname.replace('__', '_')
    vname = vname.removesuffix('_')
    return vname


def new_filename(filename):
    """
    increment filename to be an unused filename
    """
    fpath = Path(filename)
    if fpath.exists():
        fstem = fpath.stem
        fsuffix = fpath.suffix
        fsuffix = fsuffix.removeprefix('.')
        if len(fsuffix) == 0:
            fsuffix = 'txt'
        int_suffix = True
        fsint = 0
        try:
            fsint = int(fsuffix)
        except (ValueError, TypeError):
            int_suffix = False
        while fpath.exists():
            fsint += 1
            if int_suffix:
                fpath = Path(f"{fstem}.{fsint:03d}")
            else:
                if '_' in fstem:
                    w = fstem.split('_')
                    try:
                        fsint = int(w[-1])
                        fstem = '_'.join(w[:-1])
                    except (ValueError, TypeError):
                        pass
                fpath = Path(f"{fstem}_{fsint:03d}.{fsuffix}")

    return fpath.as_posix()


def bytes2str(s):
    'byte to string conversion'
    if isinstance(s, str):
        return s
    if isinstance(s, bytes):
        return s.decode(sys.stdout.encoding)
    return str(s, sys.stdout.encoding)


def str2bytes(s):
    'string to byte conversion'
    if isinstance(s, bytes):
        return s
    return bytes(s, sys.stdout.encoding)


def strict_ascii(sinp, replacement='_'):
    """ensure a string to be truly ASCII with all characters below 128
    replacing characters will char(c) >=128 with 'replacement'"""
    t = bytes(sinp, 'UTF-8')
    return ''.join([chr(a) if a < 128 else replacement for a in t])

def pathname(input):
    """
    return a full path name from Path().as_posix() given
    a filename (str or byts) or Path object.
    """
    if isinstance(input, bytes):
        input = str(from_bytes(input).best())
    if isinstance(input, str):
        input = Path(input)
    if not isinstance(input, Path):
        raise TypeError(f"cannot get Path name from {input}")
    return input.absolute().as_posix()

def read_textfile(filename, size=None, unix_endings=True):
    """read text from a file as string

    Arguments
    ---------
    filename  (str or file): name of file to read or file-like object
    size      (int or None): maximum number of bytes to read [None]
    unix_endings (bool): f  orce line-endings to unix `\n' [True]

    Returns
    -------
    text of file as string.

    Notes
    ------
    1. text encoding is detected with charset_normalizer.from_bytes()
       which is then used to decode bytes read from file.
    2. with `unix_endings`, line endings are normalized to be newlines
       ('\\n'), so that splitting on newline will give a list of lines.
    """
    text = ''
    def decode(bytedata):
        return str(from_bytes(bytedata).best())

    if isinstance(filename, io.IOBase):
        text = filename.read(size)
        if filename.mode == 'rb':
            text = decode(text)
    else:
        with open(pathname(filename), 'rb') as fh:
            text = decode(fh.read(size))
    if unix_endings:
        text = text.replace('\r\n', '\n').replace('\r', '\n')
    return text
