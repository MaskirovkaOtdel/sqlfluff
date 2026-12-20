"""Tests for data type argument arity validation (#8589)."""

import pytest

from sqlfluff.core import Linter


def _has_unparsable(sql: str, dialect: str) -> bool:
    """Parse the SQL and report whether it contains unparsable sections."""
    parsed = Linter(dialect=dialect).parse_string(sql)
    assert parsed.tree is not None
    return "unparsable" in parsed.tree.descendant_type_set


@pytest.mark.parametrize(
    "dialect,sql",
    [
        # Over-long argument lists for restricted type families.
        ("ansi", "CREATE TABLE t (a DECIMAL(10, 2, 3));"),
        ("ansi", "CREATE TABLE t (a NUMERIC(1, 2, 3));"),
        ("ansi", "CREATE TABLE t (a VARCHAR(3, 4));"),
        ("ansi", "CREATE TABLE t (a CHAR(3, 4));"),
        ("ansi", "CREATE TABLE t (a INT(1, 2, 3));"),
        ("ansi", "CREATE TABLE t (a DECIMAL());"),
        ("postgres", "CREATE TABLE t (a DECIMAL(10, 2, 3));"),
        ("postgres", "CREATE TABLE t (a VARCHAR(3, 4));"),
        ("snowflake", "CREATE TABLE t (a VARCHAR(3, 4));"),
        ("sparksql", "CREATE TABLE t (a DECIMAL(10, 2, 3));"),
        ("sparksql", "CREATE TABLE t (a VARCHAR(3, 4));"),
        ("databricks", "CREATE TABLE t (a DECIMAL(10, 2, 3));"),
    ],
)
def test__datatype_arity__rejected(dialect, sql):
    """Wrong-arity data type arguments are unparsable."""
    assert _has_unparsable(sql, dialect)


@pytest.mark.parametrize(
    "dialect,sql",
    [
        ("ansi", "CREATE TABLE t (a DECIMAL(10, 2));"),
        ("ansi", "CREATE TABLE t (a DECIMAL(10));"),
        ("ansi", "CREATE TABLE t (a VARCHAR(3));"),
        ("ansi", "CREATE TABLE t (a INT(11));"),
        ("ansi", "CREATE TABLE t (a INT UNSIGNED);"),
        ("ansi", "CREATE TABLE t (a TIMESTAMP(6));"),
        ("ansi", "CREATE TABLE t (a CHARACTER VARYING(10));"),
        ("ansi", "CREATE TABLE t (a GEOGRAPHY(4326));"),
        # User-defined types keep the unconstrained argument list.
        ("ansi", "CREATE TABLE t (a my_custom_type(1, 2, 3));"),
        ("postgres", "CREATE TABLE t (a DECIMAL(10, 2));"),
        ("postgres", "CREATE TABLE t (a VECTOR(3));"),
        ("sparksql", "CREATE TABLE t (a DECIMAL(10, 2));"),
        ("databricks", "CREATE TABLE t (a VARCHAR(3));"),
    ],
)
def test__datatype_arity__accepted(dialect, sql):
    """Valid data type arguments still parse cleanly."""
    assert not _has_unparsable(sql, dialect)
