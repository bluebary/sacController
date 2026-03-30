import pytest

from sac.proxy.guacamole import GuacamoleInstruction


def test_encode_simple() -> None:
    instr = GuacamoleInstruction("select", "rdp")
    assert instr.encode() == "6.select,3.rdp;"


def test_encode_multiple_args() -> None:
    instr = GuacamoleInstruction("connect", "localhost", "3389", "user")
    assert instr.encode() == "7.connect,9.localhost,4.3389,4.user;"


def test_decode_simple() -> None:
    instr = GuacamoleInstruction.decode("6.select,3.rdp;")
    assert instr.opcode == "select"
    assert instr.args == ["rdp"]


def test_decode_multiple_args() -> None:
    instr = GuacamoleInstruction.decode("7.connect,9.localhost,4.3389,4.user;")
    assert instr.opcode == "connect"
    assert instr.args == ["localhost", "3389", "user"]


def test_roundtrip() -> None:
    original = GuacamoleInstruction("mouse", "100", "200", "0")
    decoded = GuacamoleInstruction.decode(original.encode())
    assert decoded.opcode == original.opcode
    assert decoded.args == original.args


def test_encode_empty_arg() -> None:
    instr = GuacamoleInstruction("connect", "host", "", "user")
    encoded = instr.encode()
    decoded = GuacamoleInstruction.decode(encoded)
    assert decoded.args == ["host", "", "user"]
