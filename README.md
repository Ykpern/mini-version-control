# Mini Version Control

This repository illustrates how revision storage differs from repeatedly copying entire folders. Files with the same content can share storage even when they appear in different snapshots.

[![Tests](https://github.com/Ykpern/mini-version-control/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/mini-version-control/actions/workflows/tests.yml)

## Content identity and ancestry

The object repository stores file content by digest and creates snapshots from changes. The commit graph independently hashes serialized trees and a parent reference. Walking parent IDs establishes reachability, and checking out a tree resolves its blob IDs back into content.

A digest identifies bytes, not a pathname. A commit's parent and tree determine history even when a blob already exists; walking ancestry and reconstructing a tree are separate operations.

### Content-addressed commit and checkout

The commit graph reuses content hashes and links each new snapshot to its parent; checkout resolves references rather than copying entire revisions.

```mermaid
flowchart TD
    A["Ordered revision patches"] --> B{"Next revision?"}
    B -->|Yes| C["Copy parent tree or create empty tree"]
    C --> D{"File patch value"}
    D -->|Null| E["Remove path from tree"]
    D -->|Text| F["Hash content into blob ID"]
    F --> G["Store blob and update tree reference"]
    E --> H{"More changes in revision?"}
    G --> H
    H -->|Yes| D
    H -->|No| I["Hash tree and parent into commit ID"]
    I --> B
    B -->|No| J["Walk parent chain from head"]
    J --> K["Resolve latest tree blob references"]
    K --> L["Reachable commits and checkout contents"]
```

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`object_repository.py`](object_repository.py) | Create content objects and trees | `Repository` |
| [`revision_replay.py`](revision_replay.py) | History and checkout inventory (scenario orchestration) | `base_run`, `run` |
| [`snapshot_graph.py`](snapshot_graph.py) | Traverse parent-linked commits | `digest`, `CommitGraph`, `analyze` |

## Three snapshots, two content objects

Initially `a.txt` and `b.txt` contain the same text. The second revision changes `a.txt` and deletes `b.txt`; the third restores the earlier content under `c.txt`. The latest checkout reconstructs the changed and reused contents with just two distinct core objects.

`revisions` is an ordered list of filename-to-text patches; a null value removes a file.

Input from [`examples/scenario.json`](examples/scenario.json):

```json
{
  "revisions": [
    {
      "a.txt": "hello",
      "b.txt": "hello"
    },
    {
      "a.txt": "changed",
      "b.txt": null
    },
    {
      "c.txt": "hello"
    }
  ]
}
```

| Measurement | Result | Report field |
| --- | --- | --- |
| Objects stored by the core workflow | `2` | `unique_objects` |
| Reachable commits | `3` | `engineering_analysis.commits` |
| Latest reconstructed tree | `{"a.txt": "changed", "c.txt": "hello"}` | `engineering_analysis.checkout` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/mini-version-control.git
cd mini-version-control
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Create two files with identical text, revise one, then delete the other. Observe object reuse and the final checkout.

## Model assumptions and limits

This is a local linear history and content-addressing demonstration, not a Git-compatible object database or distributed merge implementation.

## Algorithm verification

[`test_snapshot_graph.py`](test_snapshot_graph.py) checks the sample invariants, including:

```python
self.assertEqual(report['commits'], 3)
self.assertEqual(report['checkout']['c.txt'], 'hello')
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_object_repository.py
python test_revision_replay.py
python test_server.py
python test_snapshot_graph.py
python test_client.py
python test_batch_runner.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
