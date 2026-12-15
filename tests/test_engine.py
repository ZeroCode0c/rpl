from rpl_lib.dsl import parse_rules
from rpl_lib.engine import apply_rules, get_new_ext


def _apply(expr, text):
    rules, _ = parse_rules([expr])
    return apply_rules(text, rules)


def test_camel():
    assert _apply('camel', "mi script de prueba") == "miScriptDePrueba"


def test_snake():
    assert _apply('snake', "Mi Script De Prueba") == "mi_script_de_prueba"


def test_kebab():
    assert _apply('kebab', "Mi Script De Prueba") == "mi-script-de-prueba"


def test_ext_override():
    rules, _ = parse_rules(['ext(".jpg")'])
    assert get_new_ext(rules) == ".jpg"


def test_ext_pointfree_adds_dot():
    rules, _ = parse_rules(['ext "jpg"'])
    assert get_new_ext(rules) == ".jpg"


def test_noprefix_case_insensitive():
    assert _apply('noprefix("RAW_")', "raw_datos") == "datos"


def test_nosuffix():
    assert _apply('nosuffix("_v1")', "archivo_v1") == "archivo"


def test_regex_replace_with_flags():
    assert _apply('r(/[aeiou]/i, "*")', "Hola Mundo") == "H*l* M*nd*"
