cmake_minimum_required(VERSION 3.8)
project(temi_interfaces)
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(builtin_interfaces REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME}
 "action/MoveLift.action" "action/RunMission.action" "msg/CommandEvent.msg" "msg/RobotStatus.msg"
 "srv/SetMode.srv" "srv/Stop.srv" "srv/CheckLift.srv" DEPENDENCIES builtin_interfaces)
ament_export_dependencies(rosidl_default_runtime)
install(FILES LICENSE DESTINATION share/${PROJECT_NAME})
ament_package()
