"""Compile both UARTHandler variants, exchange frames and report 8N1 line time."""

import argparse
import math
import os
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "ExoCode" / "src"
BOARDS = {"Teensy": "ARDUINO_TEENSY41", "Nano": "ARDUINO_ARDUINO_NANO33BLE"}


def build(directory):
    # Stage sources so quoted includes resolve to the host shims.
    for name in ("UARTHandler.cpp", "UARTHandler.h", "UART_msg_t.h"):
        shutil.copyfile(SRC / name, directory / name)
    # Clang rejects initialized variable-length arrays. The packed length is
    # uint8_t, so a 256-byte scratch array covers every representable length.
    source = directory / "UARTHandler.cpp"
    code = source.read_text(encoding="utf-8")
    source.write_text(
        code.replace(
            "uint8_t _byte_data[_packed_len] = {0};", "uint8_t _byte_data[256] = {0};"
        ),
        encoding="utf-8",
    )
    compiler = os.environ.get("CXX", "g++")
    command = [compiler, "c++"] if Path(compiler).stem == "zig" else [compiler]
    binaries = {}
    for board, macro in BOARDS.items():
        binary = directory / (board + ".exe")
        subprocess.run(
            [
                *command,
                "-std=gnu++14",
                "-D" + macro,
                "-I",
                directory,
                "-I",
                HERE,
                directory / "UARTHandler.cpp",
                HERE / "probe.cpp",
                "-o",
                binary,
            ],
            check=True,
        )
        binaries[board] = binary
    return binaries


def run(binary, mode, data=()):
    return subprocess.run(
        [binary, mode],
        input=" ".join(map(str, data)),
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout.split()


def float32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


def frame(raw):
    escaped = raw.replace(b"\xdb", b"\xdb\xdd").replace(b"\xc0", b"\xdb\xdc")
    return b"\xc0" + escaped + b"\xc0"


def check_direction(sender, receiver, name, rate):
    baud, limit, scale = map(int, run(sender, "info"))
    if [baud, limit, scale] != list(map(int, run(receiver, "info"))):
        raise ValueError("Inconsistent UART settings")
    fixed = name == "Teensy"
    width = 2 if fixed else 4
    capacity = (limit - 2) // width
    print(f"{name} TX at {baud} baud | {limit} decoded bytes | up to {capacity} values")
    if fixed:
        print(f"  signed int16 / {scale}: {-32768 / scale:g} to {32767 / scale:g}")
    else:
        print("  little-endian float32")
    print("  case           values   wire B    line us   utilization")
    for label, command, joint, values in [
        ("header", 17, 0, []),
        ("signed", 18, 1, [-12.5, 0, 1.25, -0.125]),
        ("escaped IDs", 192, 219, [1]),
        ("eleven", 18, 0, [0] * 11),
        ("stuffing", 18, 0, ([1.92, 2.19] if fixed else [-2.0, -6.0]) * 5 + [0]),
        ("capacity", 18, 0, [1.25] * capacity),
    ]:
        # Reference bytes are independent of the C++ packer and serial shims.
        raw = bytes([command, joint])
        expected = []
        for value in values:
            if fixed:
                integer = math.trunc(float32(float32(value) * scale))
                raw += struct.pack("<h", integer)
                expected.append(integer / scale)
            else:
                raw += struct.pack("<f", value)
                expected.append(struct.unpack("<f", raw[-4:])[0])
        if len(raw) > limit:
            raise ValueError(f"{label} exceeds receiver capacity")
        wire = bytes(
            map(int, run(sender, "send", [command, joint, len(values), *values]))
        )
        if wire != frame(raw):
            raise ValueError(
                f"{name} {label}: unexpected frame {wire.hex()} vs {frame(raw).hex()}"
            )
        result = run(receiver, "receive", wire)
        if list(map(int, result[:3])) != [command, joint, len(values)] or len(
            result
        ) != 3 + len(values):
            raise ValueError(f"{label}: bad metadata or length {result}")
        if any(
            not math.isclose(float(a), b, rel_tol=1e-6)
            for a, b in zip(result[3:], expected)
        ):
            raise ValueError(f"{label}: received {result[3:]}, expected {expected}")
        seconds = 10 * len(wire) / baud
        print(
            f"  {label:14} {len(values):6} {len(wire):8} {seconds * 1e6:10.2f} {seconds * rate:12.2%}"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--hz", type=float, default=500, help="frames per second per direction"
    )
    rate = parser.parse_args().hz
    if not math.isfinite(rate) or rate <= 0:
        parser.error("--hz must be finite and positive")
    print(f"8N1 at {rate:g} frames/s per direction")
    with tempfile.TemporaryDirectory() as tmp:
        boards = build(Path(tmp))
        for sender, receiver in (("Teensy", "Nano"), ("Nano", "Teensy")):
            check_direction(boards[sender], boards[receiver], sender, rate)
    print("All frame and peer decode checks passed.")


if __name__ == "__main__":
    main()
