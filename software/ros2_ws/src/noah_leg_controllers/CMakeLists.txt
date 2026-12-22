cmake_minimum_required(VERSION 3.16)
project(noah_leg_controllers LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(ament_cmake QUIET)
if(ament_cmake_FOUND)
  find_package(rclcpp REQUIRED)
  find_package(controller_interface REQUIRED)
  find_package(pluginlib REQUIRED)

  add_library(${PROJECT_NAME} SHARED
    src/hardstop_homing_controller.cpp
    src/jig_jump_controller.cpp
  )
  target_include_directories(${PROJECT_NAME} PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:include>
  )
  ament_target_dependencies(${PROJECT_NAME} rclcpp controller_interface pluginlib)
  pluginlib_export_plugin_description_file(controller_interface noah_leg_controllers.xml)
  install(TARGETS ${PROJECT_NAME} ARCHIVE DESTINATION lib LIBRARY DESTINATION lib RUNTIME DESTINATION bin)
  install(DIRECTORY include/ DESTINATION include)
  install(DIRECTORY config launch DESTINATION share/${PROJECT_NAME})
  install(FILES noah_leg_controllers.xml DESTINATION share/${PROJECT_NAME})

  if(BUILD_TESTING)
    enable_testing()
    add_executable(test_leg_controllers test/test_leg_controllers.cpp)
    target_include_directories(test_leg_controllers PRIVATE include)
    add_test(NAME test_leg_controllers COMMAND test_leg_controllers)
  endif()

  ament_export_include_directories(include)
  ament_package()
else()
  enable_testing()
  add_executable(test_leg_controllers test/test_leg_controllers.cpp)
  target_include_directories(test_leg_controllers PRIVATE include)
  add_test(NAME test_leg_controllers COMMAND test_leg_controllers)
endif()
