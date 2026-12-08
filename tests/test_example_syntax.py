from pathlib import Path


def test_cantilever_example_compiles():
    path = Path(__file__).resolve().parents[1] / 'examples' / 'cantilever_fem.py'
    compile(path.read_text(encoding='utf-8'), str(path), 'exec')
