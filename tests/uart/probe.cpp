#include "UARTHandler.h"
#include <iostream>
#include <string>

SerialPort Serial1, Serial8;

int main(int argc, char** argv) {
    static_assert(sizeof(float) == 4 && sizeof(short) == 2, "Unsupported host scalar sizes");
    auto* uart = UARTHandler::get_instance();
    auto& port = MY_SERIAL;
    if (argc != 2) return 1;
    std::string mode(argv[1]);
    if (mode == "info") {
        std::cout << port.baud << ' ' << MAX_RX_LEN << ' ' << FIXED_POINT_FACTOR;
    } else if (mode == "send") {
        UART_msg_t msg{};
        int command, joint, count;
        if (!(std::cin >> command >> joint >> count) || count < 0 || count > UART_MSG_T_MAX_DATA_LEN)
            return 2;
        msg.command = command;
        msg.joint_id = joint;
        msg.len = count;
        for (int i = 0; i < count; ++i)
            if (!(std::cin >> msg.data[i])) return 3;
        uart->UART_msg(msg);
        for (auto byte : port.tx) std::cout << int(byte) << ' ';
    } else if (mode == "receive") {
        int byte;
        while (std::cin >> byte) port.rx.push_back(byte);
        auto msg = uart->poll();
        if (!port.rx.empty()) return 4;
        std::cout.precision(9);
        std::cout << int(msg.command) << ' ' << int(msg.joint_id) << ' ' << int(msg.len);
        for (int i = 0; i < msg.len; ++i) std::cout << ' ' << msg.data[i];
    } else {
        return 5;
    }
}
