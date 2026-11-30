
from app.retrieval.document_builder import build_documents


def test_one_document_is_created_per_kpi():
    catalog = {
        "departments": {"RINGFRAME": ["rf", "ring frame"]},
        "metric_types": {"pms": ["production"]},
        "data_types": {"shift": ["shift"]},
        "kpis": [
            {
                "department": "RINGFRAME",
                "metric_type": "pms",
                "data_type": "shift",
                "name": "production_quantity",
                "display_name": "Production Quantity",
                "aliases": ["production kg", "output"],
                "unit": "KG",
            }
        ],
    }

    documents = build_documents(catalog)

    assert len(documents) == 1
    assert documents[0]["search_fields"]["display_name"] == "production quantity"


def test_shared_aliases_do_not_merge_kpis():
    catalog = {
        "departments": {"RINGFRAME": ["rf"]},
        "metric_types": {"pms": ["production"]},
        "data_types": {"shift": ["shift"]},
        "kpis": [
            {
                "department": "RINGFRAME",
                "metric_type": "pms",
                "data_type": "shift",
                "name": "production_quantity",
                "display_name": "Production Quantity",
                "aliases": ["production"],
                "unit": "KG",
            },
            {
                "department": "RINGFRAME",
                "metric_type": "pms",
                "data_type": "shift",
                "name": "production_efficiency",
                "display_name": "Production Efficiency",
                "aliases": ["production"],
                "unit": "%",
            },
        ],
    }

    documents = build_documents(catalog)

    assert len(documents) == 2
    assert documents[0]["kpi_id"] != documents[1]["kpi_id"]
    assert all(
        "production" in document["search_fields"]["aliases"]
        for document in documents
    )


def test_original_catalog_definition_is_preserved():
    catalog = {
        "departments": {},
        "metric_types": {},
        "data_types": {},
        "kpis": [
            {
                "department": "RINGFRAME",
                "metric_type": "pms",
                "data_type": "shift",
                "name": "production_quantity",
                "display_name": "Production Quantity",
                "aliases": ["production kg"],
                "unit": "KG",
                "field": "production_quantity",
                "collection": "pms_RINGFRAME_shift",
            }
        ],
    }

    documents = build_documents(catalog)

    assert documents[0]["catalog_entry"]["field"] == "production_quantity"
    assert documents[0]["catalog_entry"]["collection"] == "pms_RINGFRAME_shift"
