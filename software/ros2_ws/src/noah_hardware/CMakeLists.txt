cmake_minimum_required(VERSION 3.16)
project(noah_hardware LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(ament_cmake QUIET)
if(ament_cmake_FOUND)
  find_package(hardware_interface REQUIRED)
  find_package(pluginlib REQUIRED)
  find_package(rclcpp REQUIRED)
  find_package(rclcpp_lifecycle REQUIRED)

  add_library(${PROJECT_NAME} SHARED
    src/socketcan_bus.cpp
    src/noah_can_hardware.cpp
  )
  target_include_directories(${PROJECT_NAME} PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:include>
  )
  ament_target_dependencies(${PROJECT_NAME}
    hardware_interface
    pluginlib
    rclcpp
    rclcpp_lifecycle
  )
  pluginlib_export_plugin_description_file(hardware_interface noah_hardware.xml)

  install(TARGETS ${PROJECT_NAME}
    ARCHIVE DESTINATION lib
    LIBRARY DESTINATION lib
    RUNTIME DESTINATION bin
  )
  install(DIRECTORY include/ DESTINATION include)
  install(FILES noah_hardware.xml DESTINATION share/${PROJECT_NAME})

  if(BUILD_TESTING)
    enable_testing()
    add_executable(test_noah_hardware test/test_noah_hardware.cpp)
    target_include_directories(test_noah_hardware PRIVATE include)
    add_test(NAME test_noah_hardware COMMAND test_noah_hardware)
  endif()

  ament_export_include_directories(include)
  ament_export_libraries(${PROJECT_NAME})
  ament_export_dependencies(hardware_interface pluginlib rclcpp rclcpp_lifecycle)
  ament_package()
else()
  # Standalone C++17 core test build (no ROS 2 required)
  enable_testing()
  add_executable(test_noah_hardware test/test_noah_hardware.cpp)
  target_include_directories(test_noah_hardware PRIVATE include)
  add_test(NAME test_noah_hardware COMMAND test_noah_hardware)
endif()
