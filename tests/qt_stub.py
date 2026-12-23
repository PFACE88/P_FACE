"""A permissive fake of PySide6 so UI *logic* can be exercised on machines without Qt.

Every Qt name resolves to `Stub`, which accepts any call and attribute. This catches NameErrors, wrong imports,
bad arguments to our own functions, missing translation keys and data-handling bugs. It CANNOT catch misuse of real
Qt APIs - the same test uses real PySide6 automatically when it is installed.
"""
import sys
import types


class _Meta(type):
    def __getattr__(cls, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Stub()


class Stub(metaclass=_Meta):
    def __init__(self, *a, **k):
        pass

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Stub()

    def __call__(self, *a, **k):
        return Stub()

    def _op(self, *a):
        return Stub()

    __or__ = __ror__ = __and__ = __rand__ = __invert__ = __add__ = __radd__ = __sub__ = __rsub__ = _op
    __mul__ = __rmul__ = __truediv__ = __rtruediv__ = __neg__ = __floordiv__ = __mod__ = __rmod__ = _op

    def count(self, *a):
        return 0

    def text(self, *a):
        return ""

    def toPlainText(self):
        return ""

    def restart(self):
        return 0

    def elapsed(self):
        return 0

    def value(self):
        return 0

    def isChecked(self):
        return False

    def currentData(self, *a):
        return None

    def __iter__(self):
        return iter(())

    def __len__(self):
        return 0

    def __bool__(self):
        return True

    def __contains__(self, item):
        return False

    def __int__(self):
        return 0

    def __float__(self):
        return 0.0

    def __index__(self):
        return 0

    def __lt__(self, o):
        return False

    __le__ = __gt__ = __ge__ = __lt__

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __str__(self):
        return "stub"

    def __hash__(self):
        return id(self)


def install():
    def make(name):
        mod = types.ModuleType(name)
        mod.__getattr__ = lambda attr: Stub if not attr.startswith("__") else (_ for _ in ()).throw(AttributeError(attr))
        return mod

    root = make("PySide6")
    root.__path__ = []
    sys.modules["PySide6"] = root
    for sub in ("QtCore", "QtGui", "QtWidgets"):
        m = make("PySide6." + sub)
        sys.modules["PySide6." + sub] = m
        setattr(root, sub, m)
    # Signal(...) must behave like a descriptor-free attribute; Property likewise. Stub instances are fine.
