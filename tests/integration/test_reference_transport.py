"""Round-trip observations from Stage 3 practice SQL. Never load benchmark references."""

import json

from sqlgate.inputs import _expectations
from sqlgate.sandbox import sandbox


def test_reference_transport_on_practice_copies(pg_version, postgres_version):
    from sqlgate.benchmark.references import encode_rows, write_answers

    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")
    with sandbox(pg_version, sample="orders-19", previews=True) as stack:
        result = stack.read("SELECT id, ordered_on, total FROM orders WHERE id=1")
        encoded = _expectations(encode_rows(result, ordered=False), False)
        assert encoded.rows == result.rows and encoded.columns == result.columns
        original = stack.read("SELECT id FROM orders WHERE id=1")
        preview = stack.preview("DELETE FROM orders WHERE id=1")
        first, second = write_answers(preview, original)
        assert json.loads(first)["ids"] == list(preview.ids)
        assert json.loads(second)["ids"] == [row[0] for row in original.rows]
        assert preview.rollback == "verified"
        with stack.case() as fresh:
            assert fresh.counts[2] == preview.before_count == preview.after_count


def test_python_input_matches_private_copy(pg_version, postgres_version):
    from sqlgate.benchmark.crosscheck import fingerprints
    from sqlgate.shop import build_shop

    with sandbox(pg_version, sample="multi-item") as stack:
        with stack.case() as copy:
            assert fingerprints(build_shop("multi-item")) == (copy.counts, copy.digests)
            assert fingerprints(build_shop("one-item")) != (copy.counts, copy.digests)
