FROM osrf/ros:noetic-desktop-full

ENV DEBIAN_FRONTEND=noninteractive
ENV NVIDIA_VISIBLE_DEVICES=all
ENV NVIDIA_DRIVER_CAPABILITIES=all

# Disable ROS snapshot apt sources so 403 errors on snapshots.ros.org do not block Ubuntu package installs
RUN for f in /etc/apt/sources.list.d/ros*.list; do [ -f "$f" ] && mv "$f" "$f.disabled"; done && \
    apt-get update && apt-get install -y --no-install-recommends \
    mesa-utils git python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Prevent Gazebo Classic from stalling on dead online model database lookups
ENV GAZEBO_MODEL_DATABASE_URI=""

WORKDIR /workspace/Simulator

# Auto-source ROS and the BFMC workspace in interactive shells
RUN echo "source /opt/ros/noetic/setup.bash" >> /root/.bashrc && \
    echo "[ -f /workspace/Simulator/devel/setup.bash ] && source /workspace/Simulator/devel/setup.bash" >> /root/.bashrc && \
    echo "export GAZEBO_MODEL_PATH=\$GAZEBO_MODEL_PATH:/workspace/Simulator/src/models_pkg" >> /root/.bashrc && \
    echo "export ROS_PACKAGE_PATH=/workspace/Simulator/src:\$ROS_PACKAGE_PATH" >> /root/.bashrc

CMD ["/bin/bash"]
