

def test_second_run_is_a_no_op(repo):
    """DT-20261215-012: the daily schedule must not publish the same tool twice."""
    make_tool(repo / "_queue")
    assert publish.main([]) == 0
    assert publish.main([]) == 0
    assert [p.name for p in (repo / "tools").iterdir()] == ["demo"]
