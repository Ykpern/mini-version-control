# Mini Version Control

[![Tests](https://github.com/Ykpern/mini-version-control/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/mini-version-control/actions/workflows/tests.yml)

This repository illustrates how revision storage differs from repeatedly copying entire folders. Files with the same content can share storage even when they appear in different snapshots.

## How it works

The object repository stores file content by digest and creates snapshots from changes. The commit graph independently hashes serialized trees and a parent reference. Walking parent IDs establishes reachability, and checking out a tree resolves its blob IDs back into content.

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

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/mini-version-control.git
cd mini-version-control
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`revisions` is an ordered list of filename-to-text patches; a null value removes a file.

| Field | Shape in the fixture |
| --- | --- |
| `revisions` | array (3 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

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

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `unique_objects` | Objects stored by the core workflow | `2` |
| `engineering_analysis.commits` | Reachable commits | `3` |
| `engineering_analysis.checkout` | Latest reconstructed tree | `{"a.txt": "changed", "c.txt": "hello"}` |

The `engineering_analysis` section comes from `snapshot_graph.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Create two files with identical text, revise one, then delete the other. Observe object reuse and the final checkout.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`object_repository.py`](object_repository.py) | Create content objects and trees. |
| [`revision_replay.py`](revision_replay.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`snapshot_graph.py`](snapshot_graph.py) | Traverse parent-linked commits. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `snapshot_graph.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_snapshot_graph.py`](test_snapshot_graph.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['commits'], 3)
self.assertEqual(report['checkout']['c.txt'], 'hello')
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_object_repository.py
python test_revision_replay.py
python test_server.py
python test_snapshot_graph.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

This is a local linear history and content-addressing demonstration, not a Git-compatible object database or distributed merge implementation.
