from object_repository import Repository
from pathlib import Path
from tempfile import TemporaryDirectory
with TemporaryDirectory() as d:
    r = Repository(d)
    p = Path(d) / 'demo'
    p.write_text('first')
    a = r.snapshot()
    p.write_text('second')
    b = r.snapshot()
    assert a != b and r.read(a, 'demo') == b'first' and (r.read(b, 'demo') == b'second')
    assert r.snapshot() == b
print('Snapshot tests passed')
