---
slug: crewkit-usage-hook
release: 0.14.2
note: the test-layers list for 0.14.2 alone; plan.md's front matter lists 0.15.0's layers
layers:
  - name: unit
    path: ["tests/test_usage.py"]
tests:
  - {name: tests/test_usage.py, ci: [macos-local]}
---

0.14.2 changes `report`, a function over files on disk, so its one layer is the unit layer
(`plan.md`, Tests, R1 to R6 and the missing-file case from `parity-0.14.2.md` change 3).
