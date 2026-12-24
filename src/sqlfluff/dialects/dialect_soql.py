"""The SOQL dialect.

https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql.htm
"""

from sqlfluff.core.dialects import load_raw_dialect
from sqlfluff.core.parser import (
    AnyNumberOf,
    BaseSegment,
    ParseMode,
    CodeSegment,
    LiteralSegment,
    OneOf,
    Ref,
    RegexLexer,
    Sequence,
    TypedParser,
)
from sqlfluff.dialects import dialect_ansi as ansi

ansi_dialect = load_raw_dialect("ansi")

soql_dialect = ansi_dialect.copy_as(
    "soql",
    formatted_name="Salesforce Object Query Language (SOQL)",
    docstring=(
        "The dialect for `SOQL <https://developer.salesforce.com/docs/"
        "atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql.htm>`_ "
        "(Salesforce Object Query Language)."
    ),
)

soql_dialect.insert_lexer_matchers(
    [
        # Date and datetime literals as per:
        # https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql_select_dateformats.htm
        RegexLexer(
            "datetime_literal",
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|(\+|\-)[0-9]{2}:[0-9]{2})",
            CodeSegment,
        ),
        RegexLexer(
            "date_literal",
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}",
            CodeSegment,
        ),
    ],
    before="numeric_literal",
)

date_literals = {
    "YESTERDAY",
    "TODAY",
    "TOMORROW",
    "LAST_WEEK",
    "THIS_WEEK",
    "NEXT_WEEK",
    "LAST_MONTH",
    "THIS_MONTH",
    "NEXT_MONTH",
    "LAST_90_DAYS",
    "NEXT_90_DAYS",
    "THIS_QUARTER",
    "LAST_QUARTER",
    "NEXT_QUARTER",
    "THIS_YEAR",
    "LAST_YEAR",
    "NEXT_YEAR",
    "THIS_FISCAL_QUARTER",
    "LAST_FISCAL_QUARTER",
    "NEXT_FISCAL_QUARTER",
    "THIS_FISCAL_YEAR",
    "LAST_FISCAL_YEAR",
    "NEXT_FISCAL_YEAR",
}

date_n_literals = {
    "LAST_N_DAYS",
    "NEXT_N_DAYS",
    "LAST_N_WEEKS",
    "NEXT_N_WEEKS",
    "LAST_N_MONTHS",
    "NEXT_N_MONTHS",
    "LAST_N_QUARTERS",
    "NEXT_N_QUARTERS",
    "LAST_N_YEARS",
    "NEXT_N_YEARS",
    "LAST_N_FISCAL_QUARTERS",
    "NEXT_N_FISCAL_QUARTERS",
    "LAST_N_FISCAL_YEARS",
    "NEXT_N_FISCAL_YEARS",
}

soql_dialect.sets("reserved_keywords").update(date_literals | date_n_literals)

soql_dialect.sets("bare_functions").update(date_literals)


class DateLiteralNSegment(BaseSegment):
    """A Date literal keyword that takes the :n integer suffix.

    https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql_select_dateformats.htm
    """

    type = "date_n_literal"

    match_grammar = Sequence(
        OneOf(*sorted(date_n_literals)),
        Ref("ColonSegment"),
        Ref("NumericLiteralSegment"),
        allow_gaps=False,
    )


soql_dialect.sets("unreserved_keywords").update(
    [
        "REFERENCE",
        "SCOPE",
        "SECURITY_ENFORCED",
        "SYSTEM_MODE",
        "TRACKING",
        "TYPEOF",
        "USER_MODE",
        "VIEW",
        "VIEWSTAT",
    ]
)

soql_dialect.replace(
    # The SOQL trailing clauses start with these keywords, so a table
    # reference must not swallow them as a bare alias.
    FromClauseTerminatorGrammar=ansi_dialect.get_grammar(
        "FromClauseTerminatorGrammar"
    ).copy(
        insert=[
            Ref.keyword("WITH"),
            Ref.keyword("FOR"),
            Ref.keyword("UPDATE"),
            Sequence("USING", "SCOPE"),
        ]
    ),
    Expression_C_Grammar=ansi_dialect.get_grammar("Expression_C_Grammar").copy(
        insert=[
            Ref("DateLiteralNSegment"),
            Ref("TypeofExpressionSegment"),
        ]
    ),
    DateTimeLiteralGrammar=OneOf(
        TypedParser("date_literal", LiteralSegment, type="date_literal"),
        TypedParser("datetime_literal", LiteralSegment, type="datetime_literal"),
        Sequence(
            OneOf("DATE", "TIME", "TIMESTAMP", "INTERVAL"),
            TypedParser(
                "single_quote", LiteralSegment, type="date_constructor_literal"
            ),
        ),
    ),
)


class TypeofExpressionSegment(BaseSegment):
    """A `TYPEOF` expression over a polymorphic field.

    https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql_select_typeof.htm
    """

    type = "typeof_expression"

    match_grammar = Sequence(
        "TYPEOF",
        Ref("SingleIdentifierGrammar"),
        AnyNumberOf(
            Sequence(
                "WHEN",
                Ref("SingleIdentifierGrammar"),
                "THEN",
                Ref("ExpressionSegment"),
            ),
            min_times=1,
        ),
        Sequence(
            "ELSE",
            Ref("ExpressionSegment"),
            optional=True,
        ),
        "END",
    )


class SelectStatementSegment(ansi.SelectStatementSegment):
    """A `SELECT` statement in SOQL, with its SOQL-only clauses.

    SOQL allows clauses that ANSI has no slot for, in documented
    order: `USING SCOPE` after FROM, `WITH SECURITY_ENFORCED` /
    `WITH USER_MODE` / `WITH SYSTEM_MODE` after WHERE, and
    `FOR VIEW` / `FOR REFERENCE` plus `UPDATE TRACKING` /
    `UPDATE VIEWSTAT` at the very end.

    https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql_select.htm
    """

    match_grammar = Sequence(
        Ref("SelectClauseSegment"),
        Ref("FromClauseSegment", optional=True),
        Sequence(
            "USING",
            "SCOPE",
            Ref("SingleIdentifierGrammar"),
            optional=True,
        ),
        Ref("WhereClauseSegment", optional=True),
        Sequence(
            "WITH",
            OneOf(
                "SECURITY_ENFORCED",
                "USER_MODE",
                "SYSTEM_MODE",
            ),
            optional=True,
        ),
        Ref("GroupByClauseSegment", optional=True),
        Ref("HavingClauseSegment", optional=True),
        Ref("OverlapsClauseSegment", optional=True),
        Ref("OrderByClauseSegment", optional=True),
        Ref("OffsetClauseSegment", optional=True),
        Ref("FetchClauseSegment", optional=True),
        Ref("LimitClauseSegment", optional=True),
        Ref("NamedWindowSegment", optional=True),
        Sequence(
            "FOR",
            OneOf("VIEW", "REFERENCE"),
            optional=True,
        ),
        Sequence(
            "UPDATE",
            OneOf("TRACKING", "VIEWSTAT"),
            optional=True,
        ),
        terminators=[
            Ref("SetOperatorSegment"),
            Ref("WithNoSchemaBindingClauseSegment"),
            Ref("WithDataClauseSegment"),
        ],
        parse_mode=ParseMode.GREEDY_ONCE_STARTED,
    )


class StatementSegment(ansi.StatementSegment):
    """SOQL seems to only support SELECT statements.

    https://developer.salesforce.com/docs/atlas.en-us.soql_sosl.meta/soql_sosl/sforce_api_calls_soql.htm
    """

    match_grammar = Ref("SelectableGrammar")
