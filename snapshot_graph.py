"""Content-addressed commit DAG with deduplicated blobs and reachability."""

import hashlib
import json

def digest(value):
    return hashlib.sha256(value).hexdigest()

class CommitGraph:
    def __init__(self):
        self.blobs, self.commits = {}, {}
    def commit(self, changes, parent=None):
        tree = dict(self.commits[parent]["tree"]) if parent else {}
        for path, value in changes.items():
            if value is None:
                tree.pop(path, None)
            else:
                oid = digest(value.encode())
                self.blobs[oid] = value
                tree[path] = oid
        body = {"parent": parent, "tree": tree}
        oid = digest(json.dumps(body, sort_keys=True).encode())
        self.commits[oid] = body
        return oid
    def reachable(self, head):
        visited = set()
        while head:
            if head in visited:
                raise ValueError("Commit cycle")
            visited.add(head)
            head = self.commits[head]["parent"]
        return visited
    def checkout(self, head):
        return {path: self.blobs[oid] for path, oid in self.commits[head]["tree"].items()}

def analyze(data):
    graph, head = CommitGraph(), None
    for changes in data["revisions"]:
        head = graph.commit(changes, head)
    return {"commits": len(graph.reachable(head)), "unique_blobs": len(graph.blobs),
            "checkout": graph.checkout(head) if head else {}, "head": head}
