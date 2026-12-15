import pytest

from rpl_lib.planner import PlanConflict, apply_rename_plan, build_rename_plan


def test_same_src_dst_is_dropped_silently():
    plan = build_rename_plan([("a", "a")])
    assert plan.pairs == []


def test_direct_collision_two_srcs_same_dst_raises(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("1")
    b.write_text("2")
    with pytest.raises(PlanConflict):
        build_rename_plan([(a, tmp_path / "x.txt"), (b, tmp_path / "x.txt")])


def test_dst_exists_unrelated_to_batch_raises(tmp_path):
    a = tmp_path / "a.txt"
    existing = tmp_path / "existing.txt"
    a.write_text("1")
    existing.write_text("do-not-touch")
    with pytest.raises(PlanConflict):
        build_rename_plan([(a, existing)])
    assert existing.read_text() == "do-not-touch"


def test_chain_renumber_is_applied_safely(tmp_path):
    f02 = tmp_path / "02.txt"
    f03 = tmp_path / "03.txt"
    f02.write_text("two")
    f03.write_text("three")

    # 02 -> 01, 03 -> 02  (el destino "02.txt" ya existe: es el propio f02
    # del lote, que se esta yendo a otro nombre — cadena valida)
    plan = build_rename_plan([
        (f02, tmp_path / "01.txt"),
        (f03, tmp_path / "02.txt"),
    ])
    apply_rename_plan(plan)

    assert (tmp_path / "01.txt").read_text() == "two"
    assert (tmp_path / "02.txt").read_text() == "three"
    assert not f03.exists()


def test_swap_cycle_is_applied_safely(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("A")
    b.write_text("B")

    plan = build_rename_plan([(a, b), (b, a)])
    apply_rename_plan(plan)

    assert a.read_text() == "B"
    assert b.read_text() == "A"
