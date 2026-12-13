# Retained row observations across exact COUNT

The published Python 0.7.0 wheel returns correct rows and exact totals when an
ID collection exceeds its capacity. Its typed-list COUNT helper overwrites the
row request's Context observation, however: the caller sees
`ID_SET_FALLBACK_UNSUPPORTED_SHAPE`, `UNKNOWN`, zero, rather than the row path's
`ID_SET_FALLBACK_LIMIT_EXCEEDED`, `LOWER_BOUND`, four for a three-ID cap.

The fix preserves the row observation around the independent count, using
`finally` so helper failure and invalid-count validation keep their original
exceptions. It does not change SQL, selected rows, exact total, filters or
retention capacity. This branch starts at exact release tag v0.7.0, not an
uncommitted local runtime. Public main 588fe023 has the same affected path.

## Local reproduction

From this checkout, install the project and pytest 8.4.2 / pytest-asyncio 0.26.0
in an owned virtual environment. Then run:

```sh
PYTHONPATH=src TEAQL_TELEMETRY_ENABLED=false python -m pytest -q -p no:cacheprovider \
  tests/provider/sqlite/test_retained_count_observation.py \
  tests/runtime/test_query_list.py \
  tests/provider/sqlite/test_smart_list_sqlite.py
```

The new regression really reads a three-row SQLite table and executes its
COUNT. All three cases fail on the release implementation and pass after the
fix. Two cases additionally inject a failure or invalid result *after* the
real provider count to verify error preservation; they are not claimed as
naturally occurring database failures. The selected suite has 23 passes.
Original [red](red-pytest.log), [working-tree green](green-pytest.log), and
[committed-source green](committed-pytest.log) logs remain separate. The first
green report names its pre-fix HEAD because the patch was then uncommitted;
the committed rerun pins the actual fix revision.

The separate Order application ran nine native processes against both runtime
artifacts with identical generated Python fingerprints and 24 unchanged SDK
files. Public mode fails only the capacity-observation phase. Source candidate
passes jumps, real expiry, capacity, actor/predicate key separation, empty IDs,
entry guards, actual audited writes/insertion/invalidation, restart, and the
independent database oracle with a deliberate corruption control. See the
[compact version/command/result record](verification.json). Application code
is maintained in TeaQL Case Studies 003; its public-main delivery is separate.

This is local development verification. The candidate wheel still has static
metadata version 0.7.0 and is identified by its source commit, artifact hash
and local direct URL. It is **not** a new published package, runtime rollout,
other-provider test, distributed cache, snapshot, or authorization guarantee.
No generated domain-library source was inspected or edited for API discovery.
No hosted Actions were used.
