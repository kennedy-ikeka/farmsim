import pytest

from utils.helper import get_param

@pytest.mark.parametrize('entry', [
    {'param': [(.1, 5), (.2, 50), (.3, 500)], 'value': .25, 'result': (.2, 50)},
    {'param': [(.2, 50), (.1, 5), (.3, 500)], 'value': .25, 'result': (.2, 50)}
])
def test_get_param(entry):
    p = get_param(entry['param'], entry['value'])
    assert p == entry['result']