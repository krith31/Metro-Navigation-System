#include "MetroSystem.h"
#include <exception>
#include <iostream>

int main() {
    try {
        MetroSystem system;
        system.run();
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Metro application error: " << error.what() << '\n';
        return 1;
    }
}
