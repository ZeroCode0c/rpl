import pytest

from rpl_lib.dsl import DslError, parse_rule_expr, parse_rules
from rpl_lib.engine import apply_rules


def test_pointfree_equals_classic_for_noargs():
    rules_classic, _ = parse_rules(['camel()'])
    rules_pointfree, _ = parse_rules(['camel'])
    text = "mi script de prueba"
    assert apply_rules(text, rules_classic) == apply_rules(text, rules_pointfree)


def test_pointfree_equals_classic_for_r_string():
    rules_classic, _ = parse_rules(['r("old", "new")'])
    rules_pointfree, _ = parse_rules(['r "old" "new"'])
    assert apply_rules("old thing", rules_classic) == apply_rules("old thing", rules_pointfree) == "new thing"


def test_pointfree_equals_classic_for_r_regex():
    rules_classic, _ = parse_rules(['r(/o+/i, "0")'])
    rules_pointfree, _ = parse_rules(['r /o+/i "0"'])
    assert apply_rules("OOOps", rules_classic) == apply_rules("OOOps", rules_pointfree) == "0ps"


def test_seq_pointfree_matches_classic():
    _, seq_classic = parse_rules(['seq("ep", /e(\\d+)/)'])
    _, seq_pointfree = parse_rules(['seq "ep" /e(\\d+)/'])
    assert seq_classic[1] == seq_pointfree[1] == "ep"
    assert seq_classic[2].pattern == seq_pointfree[2].pattern


def test_dot_composes_right_to_left_haskell_style():
    # f . g ejecuta g primero, despues f
    rules, _ = parse_rules(['r("a","b") . r("b","c")'])
    assert apply_rules("ab", rules) == "bc"


def test_pipe_composes_left_to_right():
    # g |> f ejecuta g primero, despues f (mismo orden que se lee)
    rules, _ = parse_rules(['r("a","b") |> r("b","c")'])
    assert apply_rules("ab", rules) == "cc"


def test_composition_with_builtins():
    rules_dot, _ = parse_rules(['noprefix "RAW_" . snake'])
    rules_pipe, _ = parse_rules(['noprefix "RAW_" |> snake'])
    text = "RAW_Datos Ventas"
    assert apply_rules(text, rules_dot) == "datos_ventas"
    assert apply_rules(text, rules_pipe) == "datos_ventas"


def test_mixing_dot_and_pipe_is_an_error():
    with pytest.raises(DslError):
        parse_rule_expr('camel . snake |> upper')


def test_noargs_builtin_rejects_stray_argument():
    with pytest.raises(DslError):
        parse_rule_expr('camel "x"')


def test_r_rejects_too_many_args():
    with pytest.raises(DslError):
        parse_rule_expr('r("a", "b", "i", "extra")')


def test_unknown_function_is_an_error():
    with pytest.raises(DslError):
        parse_rule_expr('notafunction("x")')


def test_glob_looking_argument_is_an_error():
    # rpl name '*.mp4' 'seq("x")' sin comillas -> la shell expande el glob
    # antes de que llegue a rpl; el parser debe rechazarlo con un mensaje claro
    with pytest.raises(DslError):
        parse_rule_expr('some_file.mp4')
