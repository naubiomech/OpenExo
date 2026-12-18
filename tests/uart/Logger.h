#pragma once
namespace logger {
    template<class T> void print(T) {}
    template<class... Args> void println(Args...) {}
}
