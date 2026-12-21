# Project Plan — Roboforgers-Electronerds (BFMC 2027)

**Last Updated:** 2026-12-21 (Status 1)  
**Repository:** `Roboforgers-Electronerds-BFMC2027`

## Team Roles

| Member | Role | Focus |
| :--- | :--- | :--- |
| Matei Cosmin Alecsandru | Team Lead & Simulation | Competition portal submissions, BFMC organizer coordination, Ubuntu 20.04 + ROS Noetic Gazebo setup and validation |
| Strugariu Cosmin | Repository & Integration | GitHub repo creation and administration, BFMC folder structure, project planning, integration, and supporting perception work |
| Lazaroiu Mihai | Hardware & System Setup | Battery and power-board checks, brushless motor/ESC startup verification, camera mounting check, and initial sign prep |
| Isvovaranu Vlad | Embedded & Vehicle Control | Physical car startup, wireless dashboard connection, Raspberry Pi/STM32 check, and manual control via the web frontend |
| Vasilca Maria | Perception & Reporting | Baseline YOLO26n sign detection training and webcam testing, perception module organization, and Sprint 1 report |

## Official Checkpoints (23:59 EET / EEST)

| Checkpoint | Date | Main Requirement | Status |
| :--- | :--- | :--- | :--- |
| Status 1 | 2026-12-21 | Manual control with startup code, repo, report, video | Submitted |
| Status 2 | 2027-02-01 | Link input data to rough output (e.g., camera to steering) | Planned |
| Qualifications | 2027-03-08 | Lane keeping, stop/crosswalk/priority/parking/highway reactions | Planned |
| Status 3 | 2027-04-12 | Complex intersections and obstacle reactions | Planned |
| Finals | Mid-May 2027 (TBD) | Competition runs in Cluj-Napoca | Planned |

## Timeline

```mermaid
gantt
    title Roboforgers-Electronerds - BFMC 2027 Roadmap
    dateFormat YYYY-MM-DD
    axisFormat %b %d

    section Sprint 1 (Completed)
    Hardware bring-up and ESC check          :done, s1_hw, 2026-12-08, 2026-12-15
    Manual car control via web frontend      :done, s1_ctrl, 2026-12-12, 2026-12-18
    Gazebo setup (Ubuntu 20.04 ROS Noetic)   :done, s1_sim, 2026-12-10, 2026-12-19
    YOLO26n sign detection baseline v1       :done, s1_cv, 2026-12-11, 2026-12-21
    GitHub repo and Status 1 report          :done, s1_doc, 2026-12-18, 2026-12-21
    Status 1 Submission (Dec 21)             :milestone, m1, 2026-12-21, 0d

    section Sprint 2 (Target Feb 1)
    Dataset v2 for 4 missing signs           :active, s2_data, 2026-12-22, 2027-01-12
    HSV traffic light LED calibration        :s2_hsv, 2027-01-04, 2027-01-15
    Pi 5 deployment and NCNN benchmark       :s2_pi, 2027-01-12, 2027-01-25
    Lane keeping in Gazebo                   :s2_lane, 2026-12-28, 2027-01-20
    Link camera input to steering control    :s2_link, 2027-01-18, 2027-01-31
    Status 2 Submission (Feb 1)              :milestone, m2, 2027-02-01, 0d

    section Qualifications (Target Mar 8)
    Stop and crosswalk maneuvers             :q_sc, 2027-02-02, 2027-02-16
    Priority and parking maneuvers           :q_pp, 2027-02-10, 2027-02-26
    Highway entry and exit speed control     :q_hw, 2027-02-16, 2027-03-02
    Integration and qualification video      :q_vid, 2027-03-01, 2027-03-08
    Qualifications Video (Mar 8)             :milestone, m3, 2027-03-08, 0d

    section Sprint 3 (Target Apr 12)
    Complex intersections and state machine  :s3_int, 2027-03-09, 2027-03-28
    Obstacle and pedestrian reactions        :s3_obs, 2027-03-20, 2027-04-06
    V2X integration and full testing         :s3_v2x, 2027-03-25, 2027-04-11
    Status 3 Submission (Apr 12)             :milestone, m4, 2027-04-12, 0d

    section Finals Prep (Mid-May TBD)
    Full track tuning and reliability tests  :f_tune, 2027-04-13, 2027-05-10
    BFMC 2027 Finals (mid-May TBD)           :milestone, m5, 2027-05-12, 0d
```

## Task Breakdown

| Task | Owner | Target Date | Status |
| :--- | :--- | :--- | :--- |
| Power board, ESC calibration, camera mount check | Lazaroiu Mihai | 2026-12-15 | Completed |
| `BFMCDemoCar` dashboard link & manual control via web frontend | Isvovaranu Vlad | 2026-12-18 | Completed |
| Gazebo setup on Ubuntu 20.04 / ROS Noetic + demo run | Matei Cosmin Alecsandru | 2026-12-19 | Completed |
| YOLO26n baseline (`signs_v1`, 96.74% mAP@50 test) | Vasilca Maria, Strugariu Cosmin | 2026-12-21 | Completed |
| Repo creation, BFMC structure, `.gitignore` | Strugariu Cosmin | 2026-12-21 | Completed |
| Status 1 PDF, video & portal submission | Vasilca Maria, Matei Cosmin Alecsandru, Lazaroiu Mihai | 2026-12-21 | Completed |
| Custom data for `round-about`, `no-entry`, `highway-*` | Vasilca Maria, Strugariu Cosmin, Lazaroiu Mihai | 2027-01-12 | Planned |
| HSV traffic light calibration (`6_tune_hsv.py`) | Vasilca Maria, Strugariu Cosmin | 2027-01-15 | Planned |
| Lane keeping & camera-to-steering link in Gazebo | Matei Cosmin Alecsandru, Isvovaranu Vlad | 2027-01-31 | Planned |
| Pi 5 + Camera Module 3 NCNN deployment | Isvovaranu Vlad, Vasilca Maria | 2027-01-25 | Planned |
| Autonomous sign maneuvers & qualification run | All | 2027-03-08 | Planned |
| Intersections, obstacles, V2X integration | All | 2027-04-12 | Planned |