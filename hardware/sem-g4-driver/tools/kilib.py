"""Load KiCad symbols (flattening 'extends') and compute pin geometry."""
import copy, math, os
from sexpr import parse, find, findall, Sym

LIBDIR = "/usr/share/kicad/symbols"
_cache = {}

PROJECT_LIBDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad")


def _lib(name):
    if name not in _cache:
        local = os.path.join(PROJECT_LIBDIR, name + ".kicad_sym")   # project symbols (SEM_G4)
        path = local if os.path.exists(local) else os.path.join(LIBDIR, name + ".kicad_sym")
        with open(path) as f:
            root = parse(f.read())[0]
        _cache[name] = {s[1]: s for s in findall(root, "symbol")}
    return _cache[name]

def get_symbol(libid):
    """Return flattened symbol s-expr named 'Lib:Name'."""
    lib, name = libid.split(":", 1)
    syms = _lib(lib)
    s = copy.deepcopy(syms[name])
    ext = find(s, "extends")
    if ext:
        parent = get_symbol(lib + ":" + ext[1])
        # parent props overridden by child props
        child_props = {p[1]: p for p in findall(s, "property")}
        new = [Sym("symbol"), name]
        for x in parent[2:]:
            if isinstance(x, list) and x[0] == "property":
                new.append(child_props.pop(x[1], x))
            elif isinstance(x, list) and x[0] == "symbol":
                sub = copy.deepcopy(x)
                pname = parent[1].split(":")[-1]
                sub[1] = sub[1].replace(pname, name, 1)
                new.append(sub)
            else:
                new.append(x)
        for p in child_props.values():
            new.append(p)
        s = new
    s = copy.deepcopy(s)
    s[1] = libid
    return s

def pins(sym):
    """List of dicts: number, name, type, x, y, angle, unit (symbol coords, y up)."""
    out = []
    base = sym[1].split(":")[-1]
    for sub in findall(sym, "symbol"):
        parts = sub[1].rsplit("_", 2)
        unit = int(parts[-2])
        if int(parts[-1]) > 1:      # De Morgan alternate body style: same pins again
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            nm = find(p, "name")[1]
            num = find(p, "number")[1]
            hide = any(isinstance(x, Sym) and x == "hide" for x in p)
            out.append(dict(number=num, name=nm, type=str(p[1]), x=float(at[1]),
                            y=float(at[2]), angle=float(at[3]) if len(at) > 3 else 0.0,
                            unit=unit, hidden=hide))
    return out

def prop(sym, key):
    for p in findall(sym, "property"):
        if p[1] == key:
            return p[2]
    return None
