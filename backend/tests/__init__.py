"""
Blocks real network access for the whole test suite.

Three tests mocked `requests.post` but left `requests.get` alone, so the
model-discovery lookup reached openrouter.ai for real. On a developer's
machine that only made the suite slow and non-deterministic; in CI, where
there are no API keys, it failed the build - and the log filled with
"model rejected, trying the next candidate" for a minute before giving up.

Blocking it here rather than fixing three call sites means the next test
that forgets a mock fails loudly and immediately, with a message saying
exactly what to do, instead of quietly depending on a provider being up.
"""

import requests

_REAL = {"get": requests.get, "post": requests.post, "request": requests.request}


def _blocked(name):
    def guard(*args, **kwargs):
        target = str(args[0]) if args else "?"
        raise AssertionError(
            f"A test tried to reach the network: {name.upper()} {target}\n"
            f"Tests must not depend on a provider being reachable. Patch it:\n"
            f'    with patch("requests.{name}", fake_response):'
        )

    return guard


for _name in _REAL:
    setattr(requests, _name, _blocked(_name))
