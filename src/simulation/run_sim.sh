#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_NAME="${BFMC_IMAGE:-bfmc-sim:noetic}"

xhost +local:docker

docker run -it --rm \
  --name bfmc_sim \
  --gpus all \
  --net=host \
  --ipc=host \
  -e DISPLAY="$DISPLAY" \
  -e QT_X11_NO_MITSHM=1 \
  -e NO_AT_BRIDGE=1 \
  -e NVIDIA_VISIBLE_DEVICES=all \
  -e NVIDIA_DRIVER_CAPABILITIES=all \
  -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
  -v "$SCRIPT_DIR/Simulator:/workspace/Simulator:rw" \
  "$IMAGE_NAME"
