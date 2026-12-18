# Nano and Teensy UART budget

Run from the repository root with Python 3.9+ and a working GNU C++14 compiler on a little-endian desktop.

```sh
python tests/uart/budget.py --hz 500
```

Set `CXX` to the compiler executable path to override g++. For Zig, set it to the path of `zig` or `zig.exe`. The script adds the c++ subcommand. It builds in a temporary directory and never opens a serial port.

## What the test checks

The runner builds [UARTHandler.cpp](../../ExoCode/src/UARTHandler.cpp) twice, once for each board macro. For each case it captures the bytes from the sender's `UART_msg`, compares them with an independent Python reference frame and passes them to the other board's `poll`. A mismatch in framing, command, joint, count or decoded values fails the run. Utilization over 100% is a capacity finding and does not fail a correct round trip.

The cases cover an empty payload, signed and fractional values, reserved bytes in the header, eleven zeros, eleven values selected for escaping, and the largest whole payload fitting the receive buffer. IDs are synthetic and no command is dispatched.

## Reading the results

[Config.h](../../ExoCode/src/Config.h) selects a 500 Hz control loop and enables real-time **I²C**. [UART_commands.h](../../ExoCode/src/UART_commands.h) routes real-time data according to that flag. The table models a hypothetical UART stream at one frame per control tick. It does not measure the default telemetry path. Eleven values matches the bilateral ankle length in [RealTimeI2C.h](../../ExoCode/src/RealTimeI2C.h).

| Sender | 11 zeros | Line time | Load at 500 Hz | Escape-heavy sample | Load at 500 Hz |
| --- | ---: | ---: | ---: | ---: | ---: |
| Teensy | 26 bytes | 1.016 ms | 50.78% | 36 bytes | 70.31% |
| Nano | 48 bytes | 1.875 ms | 93.75% | 63 bytes | 123.05% |

At 256000 baud with 8N1 framing, each byte takes 10 bit periods. Multiply wire bytes by 10 and divide by baud to get seconds per frame. Multiply by the requested frame rate for each direction independently. At 500 Hz the budget is 51.2 bytes per tick. The 63-byte sample would need 2.461 ms in a 2 ms period. The examples are neither statistical averages nor worst-case guarantees.

Two metadata bytes count against the 64-byte decoded limit. The Teensy sends signed 16-bit values scaled by 100, giving 31 slots and a representable range of −327.68 to 327.67 with 0.01 steps. Conversion truncates toward zero. The Nano sends 32-bit floats, giving 15 slots. Two END delimiters and one extra byte for each escaped END or ESC increase line time without consuming decoded slots.

## Boundaries of the test

The host supplies serial queues, a synthetic clock, silent logging and little-endian conversion helpers in place of the board libraries. The temporary source copy substitutes a 256-byte scratch array for one initialized variable-length array rejected by Clang. The firmware still computes the transmitted length. The repository firmware remains unchanged.

Frames arrive fully buffered. This does not exercise split packets, timeout recovery, board scheduling, BLE, electrical behavior or hardware throughput. To compare with hardware, capture each UART direction passively on a bench, record baud and frame intervals, and compare byte counts for the same payload. Keep I²C measurements separate.
