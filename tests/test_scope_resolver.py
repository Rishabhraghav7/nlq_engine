
from app.retrieval.scope_resolver import resolve_metric_scope
from app.retrieval.scope_resolver import resolve_department_scope


def test_defaults_to_priority_order():
    scope = resolve_metric_scope("show total production kgs")

    assert scope.metric_types == ("PMS", "QMS", "CMS")
    assert scope.explicit is False


def test_detects_explicit_pms():
    scope = resolve_metric_scope("show production in pms")

    assert scope.metric_types == ("PMS",)
    assert scope.explicit is True


def test_detects_explicit_qms():
    scope = resolve_metric_scope("show quality in QMS")

    assert scope.metric_types == ("QMS",)
    assert scope.explicit is True


def test_detects_explicit_cms():
    scope = resolve_metric_scope("show condition in cms")

    assert scope.metric_types == ("CMS",)
    assert scope.explicit is True


def test_detects_multiple_metric_types():
    scope = resolve_metric_scope("compare PMS and QMS")

    assert scope.metric_types == ("PMS", "QMS")
    assert scope.explicit is True


def test_ignores_partial_matches():
    scope = resolve_metric_scope("show production")

    assert scope.metric_types == ("PMS", "QMS", "CMS")
    assert scope.explicit is False


def test_ybs_does_not_match_ringframe():
    result = resolve_department_scope(
        "show production for Ring Frame YBS"
    )

    assert result.departments == ("RINGFRAME_YBS",)


def test_ringframe_resolves_correctly():
    result = resolve_department_scope(
        "show production for Ring Frame"
    )

    assert result.departments == ("RINGFRAME",)


def test_machine_identifier_does_not_resolve_department():
    result = resolve_department_scope(
        "show production for RF 08"
    )

    assert result.departments is None


def test_multiple_departments():
    result = resolve_department_scope(
        "compare production between Carding and YBS"
    )

    assert result.departments == ("CARDING", "RINGFRAME_YBS")