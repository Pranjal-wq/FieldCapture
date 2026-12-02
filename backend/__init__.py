import os, pathlib

_env = pathlib.Path(__file__).parent.parent / ".env"  # tiny .env loader: avoids a dependency
if _env.exists():
    for _l in _env.read_text().splitlines():
        if "=" in _l and not _l.lstrip().startswith("#"):
            _k, _v = _l.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.split("#")[0].strip())
