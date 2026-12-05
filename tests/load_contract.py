"""Load the Studio contract with a stand-in for the GenLayer runtime.

The real ``genlayer`` package runs inside GenVM. Unit tests only need the
names the contract file uses at import time, plus ``UserError`` and a
replaceable ``run_nondet_unsafe``.
"""

import importlib.util
import sys
import types
from pathlib import Path

CONTRACT_PATH = Path(__file__).resolve().parents[1] / "contracts" / "agent_milestone_auditor.py"
_MODULE = None


def install_genlayer_stub():
    gl = types.ModuleType("genlayer")
    gl.gl = gl

    class Contract:
        pass

    class Public:
        @staticmethod
        def view(fn):
            return fn

        @staticmethod
        def write(fn):
            return fn

    class Return:
        def __init__(self, calldata):
            self.calldata = calldata

    class UserError(Exception):
        pass

    class Vm:
        pass

    Vm.UserError = UserError
    Vm.Return = Return

    def run_nondet_unsafe(leader_fn, validator_fn):
        raise AssertionError("test did not stub gl.vm.run_nondet_unsafe")

    def exec_prompt(*args, **kwargs):
        raise AssertionError("test did not stub gl.nondet.exec_prompt")

    Vm.run_nondet_unsafe = staticmethod(run_nondet_unsafe)

    class Nondet:
        pass

    Nondet.exec_prompt = staticmethod(exec_prompt)

    gl.Contract = Contract
    gl.public = Public
    gl.vm = Vm
    gl.nondet = Nondet
    sys.modules["genlayer"] = gl
    return gl


def load_auditor():
    global _MODULE
    if _MODULE is not None:
        return _MODULE
    install_genlayer_stub()
    spec = importlib.util.spec_from_file_location("agent_milestone_auditor_under_test", CONTRACT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    _MODULE = module
    return module
