cmake_minimum_required(VERSION 3.14)
project(MetroApp VERSION 1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(MINGW)
    # Keep Windows executables usable without copying MinGW runtime DLLs.
    add_link_options(-static)
endif()

# Reuse the same implementation in the application and every test executable.
add_library(metro_core STATIC
    src/Station.cpp
    src/Graph.cpp
    src/RoutePlanner.cpp
    src/MetroData.cpp
)
target_include_directories(metro_core PUBLIC include)
if(MSVC)
    target_compile_options(metro_core PRIVATE /W4)
else()
    target_compile_options(metro_core PRIVATE -Wall -Wextra -Wpedantic)
endif()

# Main application
add_executable(metro_app
    src/main.cpp
    src/MetroSystem.cpp
)
target_link_libraries(metro_app PRIVATE metro_core)

# Test executable
add_executable(test_metro
    tests/test_routes.cpp
)
target_link_libraries(test_metro PRIVATE metro_core)

add_executable(test_regressions tests/test_regressions.cpp)
target_link_libraries(test_regressions PRIVATE metro_core)

# Enable testing
enable_testing()
add_test(NAME MetroTests COMMAND test_metro)
add_test(NAME RegressionTests COMMAND test_regressions)

find_package(Python3 COMPONENTS Interpreter QUIET)
if(Python3_Interpreter_FOUND)
    add_test(NAME CommandLineTests
        COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tests/test_cli.py"
                "$<TARGET_FILE:metro_app>")
endif()
