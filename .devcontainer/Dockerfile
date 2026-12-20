FROM mcr.microsoft.com/devcontainers/base:jammy
ENV DEBIAN_FRONTEND=noninteractive

# Package sources: ROS 2 and Gazebo
RUN curl -fsSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros.gpg \
 && curl -fsSL https://packages.osrfoundation.org/gazebo.gpg -o /usr/share/keyrings/gazebo.gpg \
 && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros.gpg] http://packages.ros.org/ros2/ubuntu jammy main" > /etc/apt/sources.list.d/ros2.list \
 && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/gazebo.gpg] https://packages.osrfoundation.org/gazebo/ubuntu-stable jammy main" > /etc/apt/sources.list.d/gazebo.list

# ROS 2 Humble
RUN apt-get update && apt-get upgrade -y \
 && apt-get install -y ros-humble-desktop ros-dev-tools \
 && rm -rf /var/lib/apt/lists/*

# Gazebo Harmonic, arm controllers and build tools
RUN apt-get update && apt-get install -y \
      gz-harmonic ros-humble-ros-gzharmonic \
      ros-humble-xacro ros-humble-ros2-control ros-humble-ros2-controllers \
      ros-humble-joint-state-publisher ros-humble-joint-state-publisher-gui \
      ros-humble-rqt-joint-trajectory-controller \
      ros-humble-ament-lint-auto ros-humble-ament-lint-common \
      gdb xterm mesa-utils rapidjson-dev libopencv-dev \
      libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
      gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl \
 && rm -rf /var/lib/apt/lists/*

# No graphics card in the cloud: draw on the processor
ENV LIBGL_ALWAYS_SOFTWARE=1 QT_X11_NO_MITSHM=1 GZ_VERSION=harmonic GZ_SIM_RESOURCE_PATH=""
RUN echo 'source /opt/ros/humble/setup.bash' >> /home/vscode/.bashrc
