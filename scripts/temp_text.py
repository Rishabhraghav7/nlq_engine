
from app.retrieval.scope_resolver import (
    resolve_department_scope,
    resolve_metric_scope,
)


test_queries = [
    "production RF01 yesterday",
    "production in Ring Frame today",
    "voltage in Ring Frame today",
    "production in Ring Frame YBS today",
    "QMS quality in Ring Frame",
    "CMS current in Ring Frame",
    "production in Carding today",
]

for query in test_queries:
    department_scope = resolve_department_scope(query)
    metric_scope = resolve_metric_scope(query)

    print(f"\nQuery: {query}")
    print(f"Department: {department_scope.departments}")
    print(f"Department explicit: {department_scope.explicit}")
    print(f"Metric type: {metric_scope.metric_types}")
    print(f"Metric explicit: {metric_scope.explicit}")
