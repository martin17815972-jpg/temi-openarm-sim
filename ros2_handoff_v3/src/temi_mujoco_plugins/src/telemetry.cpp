#include <mujoco_ros2_control_plugins/mujoco_ros2_control_plugins_base.hpp>
#include <pluginlib/class_list_macros.hpp>
#include <sensor_msgs/msg/joint_state.hpp>
#include <nav_msgs/msg/odometry.hpp>
#include <std_msgs/msg/string.hpp>
#include <sstream>
#include <cmath>
namespace temi_mujoco_plugins {
class Telemetry : public mujoco_ros2_control_plugins::MuJoCoROS2ControlPluginBase {
 rclcpp::Publisher<sensor_msgs::msg::JointState>::SharedPtr passive_;
 rclcpp::Publisher<nav_msgs::msg::Odometry>::SharedPtr odom_;
 rclcpp::Publisher<std_msgs::msg::String>::SharedPtr contacts_;
 int base_=-1; double last_=-1;
 public:
 bool init(rclcpp::Node::SharedPtr node,const mjModel* m,mjData*) override {
  const auto topic=[&](const std::string & key,const std::string & value){const std::string name="mujoco_plugins.telemetry."+key;return node->has_parameter(name)?node->get_parameter(name).as_string():node->declare_parameter<std::string>(name,value);};
  passive_=node->create_publisher<sensor_msgs::msg::JointState>(topic("passive_topic","/backend/passive_joint_states"),1);
  odom_=node->create_publisher<nav_msgs::msg::Odometry>(topic("odom_topic","/backend/odom"),1);
  contacts_=node->create_publisher<std_msgs::msg::String>(topic("contacts_topic","/backend/contacts"),1);
  base_=mj_name2id(m,mjOBJ_BODY,"temi_base_link");return base_>=0;
 }
 void update(const mjModel* m,mjData* d) override {
  if(d->time>=last_ && d->time-last_<.02)return;last_=d->time;
  const auto stamp=rclcpp::Time(static_cast<int64_t>(d->time*1e9));
  sensor_msgs::msg::JointState js;js.header.stamp=stamp;
  for(int j=0;j<m->njnt;j++){const char* name=mj_id2name(m,mjOBJ_JOINT,j);if(!name)continue;std::string n(name);if(n.rfind("temi_caster",0)!=0 && n.find("_finger_joint2")==std::string::npos)continue;js.name.push_back(n);js.position.push_back(d->qpos[m->jnt_qposadr[j]]);js.velocity.push_back(d->qvel[m->jnt_dofadr[j]]);}
  passive_->publish(js);
  nav_msgs::msg::Odometry o;o.header.stamp=stamp;o.header.frame_id="odom";o.child_frame_id="temi_base_link";
  auto p=d->xpos+3*base_;auto q=d->xquat+4*base_;o.pose.pose.position.x=p[0];o.pose.pose.position.y=p[1];o.pose.pose.position.z=p[2];o.pose.pose.orientation.w=q[0];o.pose.pose.orientation.x=q[1];o.pose.pose.orientation.y=q[2];o.pose.pose.orientation.z=q[3];
  mjtNum v[6];mj_objectVelocity(m,d,mjOBJ_XBODY,base_,v,1);o.twist.twist.angular.x=v[0];o.twist.twist.angular.y=v[1];o.twist.twist.angular.z=v[2];o.twist.twist.linear.x=v[3];o.twist.twist.linear.y=v[4];o.twist.twist.linear.z=v[5];odom_->publish(o);
  std::ostringstream out;out<<"[";bool first=true;
  for(int i=0;i<d->ncon;i++){const auto & c=d->contact[i];const char* a=mj_id2name(m,mjOBJ_GEOM,c.geom[0]);const char* b=mj_id2name(m,mjOBJ_GEOM,c.geom[1]);if(!a||!b)continue;std::string x(a),y(b);if(!((x.rfind("structure_",0)==0&&y.rfind("openarm_",0)==0)||(y.rfind("structure_",0)==0&&x.rfind("openarm_",0)==0)))continue;
   mjtNum f[6];mj_contactForce(m,d,i,f);if(!first)out<<",";first=false;out<<"{\"pair\":[\""<<x<<"\",\""<<y<<"\"],\"force\":"<<std::abs(f[0])<<",\"penetration\":"<<std::max(0.,-c.dist)<<"}";}
  out<<"]";std_msgs::msg::String report;report.data=out.str();contacts_->publish(report);
 }
 void on_reset(mjData*) override {last_=-1;}
 void cleanup() override {passive_.reset();odom_.reset();contacts_.reset();}
};}
PLUGINLIB_EXPORT_CLASS(temi_mujoco_plugins::Telemetry,mujoco_ros2_control_plugins::MuJoCoROS2ControlPluginBase)
