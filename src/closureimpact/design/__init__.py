from pgmpy.base import DAG


def closure_graph() -> DAG:
    return DAG(
        [
            ("weekday", "closure"),
            ("weekday", "log_volume"),
            ("calendar_time", "closure"),
            ("calendar_time", "log_volume"),
            ("closure", "anticipation"),
            ("anticipation", "log_volume"),
            ("closure", "log_volume"),
        ]
    )


def adjustment_set() -> frozenset[str]:
    graph = closure_graph()
    graph.remove_edges_from(list(graph.out_edges("closure")))
    return frozenset(
        str(variable) for variable in graph.minimal_dseparator("closure", "log_volume")
    )
