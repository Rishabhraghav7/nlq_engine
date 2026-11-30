
from app.retrieval.hybrid_retriever import HybridRetriever


def make_result(kpi_id, score=0.5):
    return {
        "kpi_id": kpi_id,
        "score": score,
        "document": {"kpi_id": kpi_id},
    }


class StubRetriever:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def retrieve(
        self,
        query,
        top_k=30,
        metric_types=None,
        departments=None,
    ):
        self.calls.append({
            "query": query,
            "top_k": top_k,
            "metric_types": metric_types,
            "departments": departments,
        })

        results = self.results

        if metric_types is not None:
            normalized_types = {
                metric_type.upper() for metric_type in metric_types
            }
            results = [
                result
                for result in results
                if result["kpi_id"].split("::")[1].upper()
                in normalized_types
            ]

        if departments is not None:
            normalized_departments = {
                department.upper() for department in departments
            }
            results = [
                result
                for result in results
                if result["kpi_id"].split("::")[0].upper()
                in normalized_departments
            ]

        return results[:top_k]


def make_hybrid(bm25_results, dense_results):
    hybrid = HybridRetriever.__new__(HybridRetriever)
    hybrid.bm25_retriever = StubRetriever(bm25_results)
    hybrid.dense_retriever = StubRetriever(dense_results)
    return hybrid


def test_actual_production_ranks_above_target_production():
    actual = make_result("RINGFRAME::pms::shift::act_production_kgs")
    target = make_result("RINGFRAME::pms::shift::tgt_production_kgs")

    hybrid = make_hybrid(
        [actual, target],
        [actual, target],
    )

    results = hybrid.retrieve("show actual production kgs")

    assert results[0]["kpi_id"] == actual["kpi_id"]


def test_waste_related_kpi_appears_in_results():
    waste = make_result("CARDING::pms::shift::calc_waste_kg")
    efficiency = make_result("CARDING::pms::shift::machine_eff")

    hybrid = make_hybrid(
        [waste, efficiency],
        [waste, efficiency],
    )

    results = hybrid.retrieve("which machine has highest waste")

    result_ids = [result["kpi_id"] for result in results]

    assert waste["kpi_id"] in result_ids


def test_fault_related_kpi_appears_in_results():
    fault = make_result("CARDING::pms::shift::other_fault")
    efficiency = make_result("CARDING::pms::shift::machine_eff")

    hybrid = make_hybrid(
        [fault, efficiency],
        [fault, efficiency],
    )

    results = hybrid.retrieve("how many faults occurred yesterday")

    result_ids = [result["kpi_id"] for result in results]

    assert fault["kpi_id"] in result_ids


def test_results_do_not_contain_duplicate_kpi_ids():
    actual = make_result("RINGFRAME::pms::shift::act_production_kgs")
    target = make_result("RINGFRAME::pms::shift::tgt_production_kgs")

    hybrid = make_hybrid(
        [actual, target],
        [actual, target],
    )

    results = hybrid.retrieve("show actual production")

    result_ids = [result["kpi_id"] for result in results]

    assert len(result_ids) == len(set(result_ids))


def test_metric_type_filter_is_forwarded_to_both_retrievers():
    pms = make_result("RINGFRAME::pms::shift::machine_eff")
    qms = make_result("RINGFRAME::qms::shift::noil_percent")

    hybrid = make_hybrid(
        [pms, qms],
        [pms, qms],
    )

    results = hybrid.retrieve(
        "show machine efficiency",
        metric_types=("QMS",),
    )

    assert all(
        result["kpi_id"].split("::")[1] == "qms"
        for result in results
    )

    assert hybrid.bm25_retriever.calls[0]["metric_types"] == ("QMS",)
    assert hybrid.dense_retriever.calls[0]["metric_types"] == ("QMS",)


def test_empty_query_returns_empty_results():
    hybrid = make_hybrid([], [])

    results = hybrid.retrieve("")

    assert results == []

def test_department_filter_is_forwarded_to_both_retrievers():
    result = make_result("CARDING::pms::shift::machine_eff")

    hybrid = make_hybrid([result], [result])

    hybrid.retrieve(
        "show machine efficiency",
        departments=("CARDING",),
    )

    assert hybrid.bm25_retriever.calls[0]["departments"] == ("CARDING",)
    assert hybrid.dense_retriever.calls[0]["departments"] == ("CARDING",)