"""Implementation of Rule ST03."""

from sqlfluff.core.rules import BaseRule, EvalResultType, LintResult, RuleContext
from sqlfluff.core.rules.crawlers import SegmentSeekerCrawler
from sqlfluff.utils.analysis.query import Query


def _is_data_modifying_cte(cte_query: Query) -> bool:
    cte_def = cte_query.cte_definition_segment
    if cte_def is not None:
        try:
            next(
                cte_def.recursive_crawl(
                    "insert_statement",
                    "update_statement",
                    "delete_statement",
                    "merge_statement",
                    recurse_into=False,
                    no_recursive_seg_type=["select_statement"],
                )
            )
            return True
        except StopIteration:
            return False

    raise NotImplementedError("CTE definition is required")  # pragma: no cover


class Rule_ST03(BaseRule):
    """Query defines a CTE (common-table expression) but does not use it.

    **Anti-pattern**

    Defining a CTE that is not used by the query is harmless, but it means
    the code is unnecessary and could be removed.

    .. code-block:: sql

        WITH cte1 AS (
          SELECT a
          FROM t
        ),
        cte2 AS (
          SELECT b
          FROM u
        )

        SELECT *
        FROM cte1

    **Best practice**

    Remove unused CTEs.

    .. code-block:: sql

        WITH cte1 AS (
          SELECT a
          FROM t
        )

        SELECT *
        FROM cte1
    """

    name = "structure.unused_cte"
    aliases = ("L045",)
    groups = ("all", "core", "structure")
    crawl_behaviour = SegmentSeekerCrawler({"with_compound_statement"})

    def _eval(self, context: RuleContext) -> EvalResultType:
        result = []
        query: Query = Query.from_root(context.segment, dialect=context.dialect)

        # Some dialects (e.g. Postgres) have data-modifying statements in
        # WITH blocks that are always executed regardless of whether they
        # are referenced by the primary query. Do not flag those as unused.
        # https://github.com/sqlfluff/sqlfluff/issues/7084
        non_data_modifying_ctes = {
            k.upper(): k
            for k, cte in query.ctes.items()
            if not _is_data_modifying_cte(cte)
        }

        # Build the CTE dependency graph: an edge from a CTE to every other
        # CTE referenced inside its own definition. A reference only counts
        # as a "use" if it is reachable from the main (non-CTE) query body,
        # so references from inside other CTE definitions - and a CTE's
        # reference to itself - do not by themselves keep a CTE alive.
        cte_names = set(query.ctes)
        dependencies: dict[str, set[str]] = {}
        for cte_name, cte_query in query.ctes.items():
            cte_def = cte_query.cte_definition_segment
            assert cte_def is not None
            dependencies[cte_name] = {
                ref.raw_normalized(False).upper()
                for ref in cte_def.recursive_crawl("table_reference")
            } & cte_names

        # Seed reachability with the CTEs referenced directly by the main
        # query body (i.e. anywhere outside a CTE definition), plus any
        # data-modifying CTEs: those always execute, so CTEs they depend
        # on are used as well.
        reachable: set[str] = {
            ref.raw_normalized(False).upper()
            for ref in context.segment.recursive_crawl(
                "table_reference",
                no_recursive_seg_type="common_table_expression",
            )
        } & cte_names
        reachable |= cte_names - set(non_data_modifying_ctes)

        # Walk the graph from the seeds.
        stack = list(reachable)
        while stack:
            for dep in dependencies[stack.pop()]:
                if dep not in reachable:
                    reachable.add(dep)
                    stack.append(dep)

        # For any CTEs not reachable at the end, raise an issue about them.
        for name in non_data_modifying_ctes.values():
            if name.upper() in reachable:
                continue
            cte = query.ctes[name]
            result += [
                LintResult(
                    anchor=cte.cte_name_segment,
                    description=f"Query defines CTE "
                    f'"{cte.cte_name_segment.raw}" '
                    f"but does not use it.",
                )
            ]
        return result
