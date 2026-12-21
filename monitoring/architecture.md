# System Architecture — Roboforgers-Electronerds (BFMC 2027)

**Color legend:** Green = Verified (Status 1) | Yellow = Prototype implemented / integration pending | Dashed gray = Planned (Sprint 2+)

```mermaid
flowchart TB
    subgraph VEH ["Physical Vehicle (BFMC 1:10)"]
        BATT["Battery & Power Board"]
        ESC["Brushless Motor & ESC"]
        STM["STM32 Nucleo (Embedded)"]
        RPI["Raspberry Pi 5 (Brain)"]
        CAM["Camera Module 3 (CSI)"]
        BATT --> ESC
        BATT --> RPI
        CAM --> RPI
        RPI <-->|"Commands / Telemetry"| STM
        STM --> ESC
    end

    subgraph CTRL ["Manual Control via Web Frontend (Status 1)"]
        CLIENT["Web Browser (Client)"]
        DASH["Web Frontend (192.168.50.1:4200)"]
        CLIENT <-->|"BFMCDemoCar Wi-Fi"| DASH
        DASH <--> RPI
    end

    subgraph SIM ["Gazebo Simulation (Ubuntu 20.04 / ROS Noetic)"]
        GAZEBO["Gazebo Track (map_with_all_objects.launch)"]
        SIMCAM["example/camera.py"]
        SIMCTRL["example/control.py"]
        GAZEBO -->|"automobile/image_raw"| SIMCAM
        SIMCTRL -->|"automobile/command"| GAZEBO
    end

    subgraph PERC ["Perception (src/perception/sign_detection)"]
        CAMSRC["camera_source.py (USB / Picamera2)"]
        YOLO["5_live_detect.py (YOLO26n best.pt)"]
        HSV["hsv_traffic_light.py + 6_tune_hsv.py"]
        CAMSRC --> YOLO
        YOLO -->|"traffic-light ROI"| HSV
    end

    subgraph PLAN ["Planned Autonomy Stack (Sprint 2+)"]
        LANE["Lane Detection"]
        FSM["State Machine / Decision Logic"]
        V2X["V2X / Traffic Comms"]
    end

    CAM -.->|"Pi 5 deploy"| CAMSRC
    CAMSRC -.->|"Frames"| LANE
    GAZEBO -.->|"automobile/image_raw"| LANE
    YOLO -.->|"Sign class + conf"| FSM
    HSV -.->|"Red / Yellow / Green"| FSM
    LANE -.->|"Lane error"| FSM
    V2X -.->|"Track events"| FSM
    FSM -.->|"Speed / steering"| RPI
    FSM -.->|"automobile/command"| GAZEBO

    classDef done fill:#d9f2e6,stroke:#1f7a4c,stroke-width:1.5px,color:#111;
    classDef wip fill:#fff4cc,stroke:#b58900,stroke-width:1.5px,color:#111;
    classDef planned fill:#eef2f7,stroke:#5c6b7a,stroke-width:1.5px,stroke-dasharray:5 5,color:#222;

    class BATT,ESC,STM,RPI,CAM,CLIENT,DASH,GAZEBO,SIMCAM,SIMCTRL done;
    class CAMSRC,YOLO,HSV wip;
    class LANE,FSM,V2X planned;
```

## Module Map (Repository)

| Module / Component | Repo Path | Status |
| :--- | :--- | :--- |
| Main Brain startup code | `src/main.py` | Baseline (manual control verified) |
| Sign & traffic light detection | `src/perception/sign_detection/` | v1 baseline (laptop webcam tested; HSV tuning & Pi 5 deploy next) |
| Gazebo simulation notes/nodes | `src/simulation/` | Verified on Ubuntu 20.04 / ROS Noetic |
| Lane keeping, FSM & V2X | `src/` *(planned subpackages)* | Planned for Status 2 – Status 3 |