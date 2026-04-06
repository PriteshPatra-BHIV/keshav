# REVIEW_PACKET.md

---

## 1. Entry Point

```
analyzer/analyze_blockage.py → analyze_blockage(input_data)
```

Call with the INPUT CONTRACT dict. Returns the OUTPUT CONTRACT dict.

---

## 2. Core Flow (3 files)

```
analyzer/analyze_blockage.py       ← orchestrator: calls all phases in order
analyzer/root_cause_tracer.py      ← Phase 2: backward traversal to find root cause
analyzer/bottleneck_detector.py    ← Phase 3: max impact_score among blocked tasks
```

Full pipeline inside `analyze_blockage`:

```
input_data
  │
  ├─ Phase 1  blocked_task_detector.py   detect_blocked_tasks()   → blocked_task_ids
  ├─ Phase 2  root_cause_tracer.py       trace_root_causes()      → root_causes
  ├─ Phase 3  bottleneck_detector.py     detect_bottleneck()      → bottleneck
  ├─ Phase 4  impact_mapper.py           map_impact()             → impact
  └─ Phase 5  output_structurer.py       structure_output()       → final output
       └─ Phase 6  aggregator.py         aggregate_summary()      → summary block
```

---

## 3. Live Flow (Input → Output JSON)

### Input
```json
{
  "execution_id": "exec-001",
  "tasks": [
    { "task_id": "T1", "depends_on": [] },
    { "task_id": "T2", "depends_on": ["T1"] },
    { "task_id": "T3", "depends_on": ["T2"] }
  ],
  "constraint_results": [
    { "task_id": "T1", "is_valid": false, "unsatisfied_dependencies": [] },
    { "task_id": "T2", "is_valid": false, "unsatisfied_dependencies": ["T1"] },
    { "task_id": "T3", "is_valid": true,  "unsatisfied_dependencies": [] }
  ],
  "propagation_results": [
    { "task_id": "T1", "affected_tasks": ["T2", "T3"], "impact_score": 10 },
    { "task_id": "T2", "affected_tasks": ["T3"],       "impact_score": 4  }
  ]
}
```

### Output
```json
{
  "execution_id": "exec-001",
  "bottleneck": {
    "task_id": "T1",
    "impact_score": 10,
    "root_cause": "T1"
  },
  "blocked_tasks": [
    { "task_id": "T1", "root_cause": "T1" },
    { "task_id": "T2", "root_cause": "T1" }
  ],
  "summary": {
    "total_blocked_tasks": 2,
    "bottleneck_task_id": "T1",
    "max_impact_score": 10
  }
}
```

---

## 4. What Was Built

| File | Phase | Responsibility |
|------|-------|----------------|
| `blocked_task_detector.py` | 1 | Scan constraint_results, return sorted blocked task IDs |
| `root_cause_tracer.py`     | 2 | Backward BFS traversal to find deepest invalid dependency |
| `bottleneck_detector.py`   | 3 | Max impact_score among blocked tasks, tie-break by task_id |
| `impact_mapper.py`         | 4 | List and count downstream affected tasks for bottleneck |
| `output_structurer.py`     | 5 | Assemble final output matching OUTPUT CONTRACT exactly |
| `aggregator.py`            | 6 | Compute summary block (total, bottleneck_id, max_score) |
| `analyze_blockage.py`      | 7 | Main entry point wiring all phases end-to-end |
| `tests/test_phase8.py`     | 8 | Determinism proof: 10 runs per fixture, byte-for-byte identical |

---

## 5. Failure Cases

| Case | Behaviour |
|------|-----------|
| No blocked tasks | `blocked_tasks: []`, bottleneck all null/zero |
| All tasks blocked | All appear in `blocked_tasks`, highest score wins bottleneck |
| Deep chain (T5→T4→T3→T2→T1) | All trace root cause back to T1 |
| Multiple root causes | Each chain independently traces its own root cause |
| Circular dependency (T1↔T2) | `visited` set breaks the loop, output is deterministic |
| Self dependency (T1→T1) | `visited` set breaks the loop, root cause = T1 |
| Missing dependency (T2→GHOST) | GHOST returned as root cause (not in known_tasks) |
| Disconnected components | Each isolated subgraph resolved independently |
| Task missing from propagation | `impact_score` defaults to 0 |

---

## 6. Proof

Every fixture run 10 times. All 10 outputs serialized with `json.dumps(sort_keys=True)`.
Every run produces a byte-for-byte identical string.

```
test_determinism_normal_mixed          10/10 identical
test_determinism_no_blocked_tasks      10/10 identical
test_determinism_all_tasks_blocked     10/10 identical
test_determinism_deep_chain            10/10 identical
test_determinism_circular_dependency   10/10 identical
test_determinism_self_dependency       10/10 identical
test_determinism_missing_dependency    10/10 identical
test_determinism_disconnected_components 10/10 identical
test_determinism_multiple_root_causes  10/10 identical
test_input_not_mutated                 input unchanged after call
```

Determinism is guaranteed by:
- `sorted()` on all list outputs
- `max(..., key=lambda)` with lexicographic tie-break
- No randomness, no global state, no timestamps
- Input deep-copied before each run in proof tests

---

**Total: 72/72 tests passing across all 8 phases.**
