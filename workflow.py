"""Snapshot successive revisions, calculate additions, removals and changes, and verify content-addressed history."""
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from app import Repository

def run(data):
    with TemporaryDirectory() as d:
        root = Path(d)
        repo = Repository(root)
        history = []
        previous = {}
        for revision in data['revisions']:
            for name, text in revision.items():
                p = root / name
                if p.resolve().parent != root or name.startswith('.'):
                    raise ValueError('Simple filename required')
                if text is None:
                    p.unlink(missing_ok=True)
                else:
                    p.write_text(text, encoding='utf-8')
            commit = repo.snapshot()
            manifest = json.loads((repo.meta / 'snapshots' / commit).read_text())
            history.append({'commit': commit, 'added': sorted(manifest.keys() - previous.keys()), 'removed': sorted(previous.keys() - manifest.keys()), 'changed': sorted((k for k in manifest.keys() & previous.keys() if manifest[k] != previous[k]))})
            previous = manifest
        return {'history': history, 'unique_objects': len(list((repo.meta / 'objects').iterdir()))}
