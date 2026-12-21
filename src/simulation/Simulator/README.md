# BFMC Simulator (Docker + GPU)

GPU-accelerated Docker setup for the Bosch Future Mobility Challenge (ROS Noetic + Gazebo Classic) with the team's 2026–2027 map.

## Prerequisites

* Ubuntu host with **Docker Engine** and the **NVIDIA Container Toolkit** configured (for `--gpus all`)
* Your host user in the `docker` group (`sudo usermod -aG docker $USER`, then log out and back in)
* An active graphical desktop session (for Gazebo and OpenCV windows)

## 1. Build the Image (First Time)

```bash
cd src/simulation
docker build -t bfmc-sim:noetic .
```

## 2. Launch the Container & Compile (First Time)

```bash
./run_sim.sh
```

Inside the container (`root@...:/workspace/Simulator#`), verify the GPU is active and compile the catkin workspace once:

```bash
# Confirm hardware rendering (should show direct rendering: Yes and your NVIDIA GPU)
glxinfo -B | grep -E "OpenGL vendor|OpenGL renderer|direct rendering"

# Build utils messages first, then the rest of the workspace
source /opt/ros/noetic/setup.bash
catkin_make --pkg utils && catkin_make
source devel/setup.bash
```

*(Because `./Simulator` is mounted into the container, `build/` and `devel/` persist on your host and are ignored by Git.)*

## 3. Run the Simulator (Terminal 1)

Inside the container:

```bash
# Light scene (track + car)
roslaunch sim_pkg map_with_car.launch

# Heavy scene (all signs, semaphores, vehicles, pedestrians)
roslaunch sim_pkg map_with_all_objects.launch
```

## 4. Run Camera & Control (Terminals 2 & 3)

Keep Terminal 1 running and attach new host terminals to the same `bfmc_sim` container.

**Terminal 2 — Camera preview:**
```bash
docker exec -it bfmc_sim bash
source /workspace/Simulator/devel/setup.bash
rosrun example camera.py
```

**Terminal 3 — Keyboard control:**
```bash
docker exec -it bfmc_sim bash
source /workspace/Simulator/devel/setup.bash
rosrun example control.py
```

**Reset the car pose** (without restarting Gazebo):
```bash
rosservice call /gazebo/reset_simulation
```

## Quick Fixes

| Issue | Fix |
|---|---|
| `permission denied` on `docker.sock` | Run `newgrp docker` in that host terminal (or log out/in) |
| `permission denied` on `camera.py` / `control.py` | Run `find /workspace/Simulator/src/example -name "*.py" -exec chmod +x {} +` inside the container |
| `unable to open display ""` (SSH / headless shell) | Check `ls /tmp/.X11-unix` and run `export DISPLAY=:0` (or `:1`) before `./run_sim.sh` |
| Camera still shows old track after map edit | Run `killall -9 gzserver gzclient rosmaster roscore` inside the container, then relaunch |
| Keys don't steer properly over RustDesk | Switch RustDesk's keyboard setting to **Map mode** |
| `canberra-gtk-module` message from `camera.py` | Harmless GTK warning; ignore it and check the `Frame preview` window |