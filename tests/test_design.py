from closureimpact.design import adjustment_set, closure_graph


def test_graph_derives_adjustment_without_conditioning_on_mediators() -> None:
    assert adjustment_set() == {"weekday", "calendar_time"}
    backdoor = closure_graph()
    backdoor.remove_edges_from(list(backdoor.out_edges("closure")))
    controls = adjustment_set()
    assert not backdoor.is_dconnected("closure", "log_volume", observed=list(controls))
    for control in controls:
        assert backdoor.is_dconnected("closure", "log_volume", observed=list(controls - {control}))
    assert closure_graph().has_edge("closure", "anticipation")
