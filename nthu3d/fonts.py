"""Fonts: every font is loaded once and shared by all the texts written in it.

Ursina empties a font (font.clear()) each time a Text is made: every line of every dialog had its letters drawn anew,
into a picture of its own that was never given back - opening the Timetable took a quarter of a second and 3 MB.  Here
Text.font hands out the same, filled font again and again; its letters are drawn the first time they are needed.

Ursina's own font has no Chinese characters (nor the pinyin letters with a caron: ǐ, ǎ ...): a text with any of them is
written in a Chinese font of this computer instead, if there is one.
"""

import builtins
import os

from panda3d.core import Filename, loadPrcFileData
from ursina import Text

loadPrcFileData("", "text-page-size 1024 1024")          # (all the letters of a font on one picture)

_BOLD = (r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\msjh.ttc",               # Microsoft JhengHei (Windows)
         "/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc",        # macOS
         "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc")
_PLAIN = (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msjh.ttc",           # (Microsoft YaHei first: JhengHei has no pinyin)
          "/System/Library/Fonts/PingFang.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc") + _BOLD
_fonts = {}                                              # file -> the font, ready to write with


def _first(paths):
    for p in paths:
        if os.path.exists(p):
            return Filename.fromOsSpecific(p).getFullpath()
    return None


def cjk_font():
    """A bold font with Chinese characters on this computer (as Panda3D writes its path), or None."""
    return _first(_BOLD)


CJK_PLAIN = _first(_PLAIN)


def needs_cjk(text):
    """Are there letters in `text` that Ursina's own font does not have: Chinese characters, zhuyin, pinyin carons?"""
    return not text.isascii() and any(c >= "\u2e80" or "\u01cd" <= c <= "\u01dc" for c in text)


def shared_font(path):
    """The font of this file, or None when it cannot be read."""
    f = _fonts.get(path)
    if f is None:
        f = builtins.loader.loadFont(path)
        if f:
            f.clear()
            f.setPixelsPerUnit(Text.default_resolution)
            f.setLineHeight(1)
            _fonts[path] = f
    return f


def font_for(text):
    """The font a text of the UI is written in."""
    f = shared_font(CJK_PLAIN) if CJK_PLAIN and needs_cjk(text) else None
    return f or shared_font(Text.default_font)


def _set_font(self, path):
    f = shared_font(path)
    if f:
        self._font = f
        if self.text:
            self.text = self.raw_text


def _set_text(self, text):
    f = getattr(self, "_font", None)
    if text and f is not None and f in (_fonts.get(Text.default_font), _fonts.get(CJK_PLAIN)):
        self._font = font_for(str(text))                 # (a text in a font of its own - a shop sign - keeps it)
    _text.fset(self, text)


_text = Text.text
Text.font = property(lambda self: self._font, _set_font)
Text.resolution = property(lambda self: self._font.getPixelsPerUnit(), lambda self, v: None)     # (one for all)
Text.text = property(_text.fget, _set_text)
