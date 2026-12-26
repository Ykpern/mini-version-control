import hashlib, json
from pathlib import Path

class Repository:

    def __init__(self, root):
        self.root = Path(root).resolve()
        self.meta = self.root / '.mini-vcs'
        (self.meta / 'objects').mkdir(parents=True, exist_ok=True)
        (self.meta / 'snapshots').mkdir(exist_ok=True)

    def snapshot(self):
        manifest = {}
        for p in sorted(self.root.rglob('*')):
            if p.is_file() and (not p.is_symlink()) and (not p.is_relative_to(self.meta)):
                data = p.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                (self.meta / 'objects' / digest).write_bytes(data)
                manifest[p.relative_to(self.root).as_posix()] = digest
        raw = json.dumps(manifest, sort_keys=True).encode()
        commit = hashlib.sha256(raw).hexdigest()
        (self.meta / 'snapshots' / commit).write_bytes(raw)
        return commit

    def read(self, commit, path):
        if len(commit) != 64 or any((c not in '0123456789abcdef' for c in commit)):
            raise ValueError('Invalid commit')
        manifest = json.loads((self.meta / 'snapshots' / commit).read_text())
        return (self.meta / 'objects' / manifest[path]).read_bytes()
if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('directory', nargs='?', default='.')
    a = p.parse_args()
    print(Repository(a.directory).snapshot())
