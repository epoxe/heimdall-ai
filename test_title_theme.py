import unittest,ctypes
from title_theme import apply_colors
from norseline_theme import BG,TEXT,ACCENT,colorref
class ThemeTests(unittest.TestCase):
    def test_native_palette(self):
        calls=[]
        def setter(handle,key,p,size):
            calls.append((handle,key,ctypes.cast(p,ctypes.POINTER(ctypes.c_uint32)).contents.value,size))
            return -1
        apply_colors(123,setter)
        self.assertEqual(calls,[(123,20,1,4),(123,35,colorref(BG),4),(123,36,colorref(TEXT),4),(123,34,colorref(ACCENT),4)])
