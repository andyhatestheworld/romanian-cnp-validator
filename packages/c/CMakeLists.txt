cmake_minimum_required(VERSION 3.16)

project(romanian_cnp
    VERSION 1.0.0
    DESCRIPTION "Validate, parse and generate Romanian personal numeric codes (CNP)"
    HOMEPAGE_URL "https://github.com/andyhatestheworld/romanian-cnp-validator"
    LANGUAGES C CXX)

set(ROMANIAN_CNP_IS_TOP_LEVEL OFF)
if(CMAKE_CURRENT_SOURCE_DIR STREQUAL CMAKE_SOURCE_DIR)
    set(ROMANIAN_CNP_IS_TOP_LEVEL ON)
endif()

option(ROMANIAN_CNP_BUILD_TESTS "Build the tests" ${ROMANIAN_CNP_IS_TOP_LEVEL})
option(ROMANIAN_CNP_BUILD_PLAYGROUND "Build the terminal playground (examples/c)" ${ROMANIAN_CNP_IS_TOP_LEVEL})
option(ROMANIAN_CNP_INSTALL "Generate the install target" ${ROMANIAN_CNP_IS_TOP_LEVEL})

# ---- library ------------------------------------------------------------------

add_library(romanian_cnp src/cnp.c src/cnp_counties.c)
add_library(romanian_cnp::romanian_cnp ALIAS romanian_cnp)

target_include_directories(romanian_cnp PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:include>)
target_compile_features(romanian_cnp PUBLIC c_std_11 cxx_std_17)
set_target_properties(romanian_cnp PROPERTIES C_EXTENSIONS OFF VERSION ${PROJECT_VERSION})

function(romanian_cnp_warnings target)
    if(MSVC)
        target_compile_options(${target} PRIVATE /W4 /WX /utf-8 /permissive-)
        target_compile_definitions(${target} PRIVATE _CRT_SECURE_NO_WARNINGS)
    else()
        target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic -Werror)
    endif()
endfunction()
romanian_cnp_warnings(romanian_cnp)

# ---- tests --------------------------------------------------------------------------

if(ROMANIAN_CNP_BUILD_TESTS)
    enable_testing()

    add_executable(romanian_cnp_test_c tests/test_c.c)
    target_link_libraries(romanian_cnp_test_c PRIVATE romanian_cnp)
    target_include_directories(romanian_cnp_test_c PRIVATE tests)
    romanian_cnp_warnings(romanian_cnp_test_c)
    add_test(NAME c_api COMMAND romanian_cnp_test_c)

    add_executable(romanian_cnp_test_cpp tests/test_cpp.cpp)
    target_link_libraries(romanian_cnp_test_cpp PRIVATE romanian_cnp)
    target_include_directories(romanian_cnp_test_cpp PRIVATE tests)
    romanian_cnp_warnings(romanian_cnp_test_cpp)
    add_test(NAME cpp_api COMMAND romanian_cnp_test_cpp)

    # Runner for the cross-language check (scripts/cross-check/run.sh).
    add_executable(cnp_cross_check ../../scripts/cross-check/run_c.c)
    target_link_libraries(cnp_cross_check PRIVATE romanian_cnp)
    romanian_cnp_warnings(cnp_cross_check)
endif()

# ---- playground ---------------------------------------------------------------------------

if(ROMANIAN_CNP_BUILD_PLAYGROUND)
    add_executable(cnp_playground ../../examples/c/playground.cpp)
    target_link_libraries(cnp_playground PRIVATE romanian_cnp)
    target_include_directories(cnp_playground PRIVATE tests)
    target_compile_definitions(cnp_playground PRIVATE
        CNP_PLAYGROUND_TESTS_FILE="${CMAKE_CURRENT_SOURCE_DIR}/../../examples/c/my_tests.txt")
    romanian_cnp_warnings(cnp_playground)
endif()

# ---- install --------------------------------------------------------------------------------

if(ROMANIAN_CNP_INSTALL)
    include(GNUInstallDirs)
    include(CMakePackageConfigHelpers)

    install(TARGETS romanian_cnp EXPORT romanian_cnp_targets
        ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR}
        LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
        RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
    install(DIRECTORY include/ DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})
    install(EXPORT romanian_cnp_targets
        NAMESPACE romanian_cnp::
        FILE romanian_cnpConfig.cmake
        DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/romanian_cnp)
    write_basic_package_version_file(
        ${CMAKE_CURRENT_BINARY_DIR}/romanian_cnpConfigVersion.cmake
        COMPATIBILITY SameMinorVersion)
    install(FILES ${CMAKE_CURRENT_BINARY_DIR}/romanian_cnpConfigVersion.cmake
        DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/romanian_cnp)
endif()
