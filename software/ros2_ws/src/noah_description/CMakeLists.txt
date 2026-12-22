cmake_minimum_required(VERSION 3.16)
project(noah_description)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch scripts urdf
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
