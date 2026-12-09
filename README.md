<div align="center">

# Noah

**모터 관절 하나에서 시작해 걷는 4족보행 로봇과 로봇팔까지, 단계별로 직접 만들고 함께 확장하는 오픈소스 로보틱스 플랫폼**

`NOMAD v2.4.0` · `Board1 v1.1 (ESP32-S3 + SimpleFOC)` · `ROS 2 Jazzy` · `MuJoCo 3.x` · `Fusion 360 + CadLearning`

[무엇을 만드나요](#무엇을-만들게-되나요) · [전공별 기여 지도](#전공분야별-시작--기여-지도) · [초보자 시작 가이드](#처음이어도-바로-따라-하는-3단계) · [PC 검증 명령](#하드웨어-없이-돌려보는-검증) · [프로젝트 구조](#프로젝트-구조-및-진행-현황)

<br/>

![Noah v2.4.0 Modular 12-DOF QDD Quadruped and Mobile Manipulation Platform](docs/assets/noah_hero_banner.png)

</div>

---

## 왜 Noah인가요?

로봇을 좋아하지만 *"회로, 3D 모델링, C++, ROS 2를 다 알아야 시작할 수 있지 않을까?"* 하고 망설이는 분들을 위해 만들었습니다. Noah는 MIT Mini Cheetah에서 영감을 받은 **QDD(손으로 밀면 부드럽게 움직이는 저감속 역구동) 12관절 4족보행 로봇**을 누구나 한 단계씩 따라 할 수 있는 크기와 설명서로 나눈 프로젝트입니다.

비싼 부품이나 3D 프린터가 당장 없어도 괜찮습니다. 내 PC에서 3D 설계 화면 안내를 따라 그려보거나, 가상 모터와 MuJoCo 물리 시뮬레이션만 먼저 돌려보고, 내 전공에 맞는 파트 하나만 골라 바로 기여할 수 있습니다.

| 막막한 지점 | Noah가 준비한 해결책 |
| :--- | :--- |
| **어디서부터 읽어야 할지 몰라요** | 설계 원리를 정리한 **Tier 1 레퍼런스 9편**과 레고 설명서처럼 따라 하는 **Tier 2 실습 가이드 55편**을 [통합 가이드 허브](docs/GUIDES_INDEX.md)에 나누어 두었습니다. |
| **3D CAD가 너무 어렵게 느껴져요** | 내장 `tools/cadlearning` 기반 [**`CadLearning` (`CadPilot Overlay`)**](cad/cadpilot/README.md)이 Fusion 360 위에 55자 이하 짧은 안내와 반투명 3D 실루엣(`Alt + G`)을 띄워 줍니다. 어려운 형상은 `[시범]`으로 보고 `Ctrl + Z`로 되돌려 연습할 수 있습니다. |
| **펌웨어 코드를 맞게 짰는지 모르겠어요** | `ESP32-S3` 핵심 제어 로직을 학습용 `___` 빈칸으로 비워 두고 자동 채점기(`grade.ps1`)를 붙였습니다. 한 단계씩 채우고 명령어 한 줄로 바로 합격 여부를 확인합니다. |
| **부품이나 다른 팀 작업을 기다려야 하나요?** | 모듈 간 고정 경계 계약([contracts/](contracts/README.md))과 독립 스텁(`vcan0~4`, 외곽 더미 `STEP`, MuJoCo 트윈) 덕분에 **앞 단계 하드웨어 없이도 모든 트랙을 독립 시작**할 수 있습니다. |

---

## 무엇을 만들게 되나요?

| 12-DOF 4족보행 본체 (`Phase 3~5`) | QDD 액추에이터 `Act-B` 분해도 (`Phase 1A/1B`) | 상판 로봇팔 확장 (`Phase 6`) |
| :---: | :---: | :---: |
| ![Noah 12-DOF QDD 4족보행 로봇 예상 완성도](docs/assets/noah_quadruped_concept.png) | ![Noah QDD 액추에이터 모듈 예상 분해도](docs/assets/noah_actuator_exploded.png) | ![Noah 모듈형 로봇팔 모바일 매니퓰레이션 예상 완성도](docs/assets/noah_modular_arm_concept.png) |
| 블랙 `1515` 알루미늄 케이지에 4개의 다리, `-12 mm` 드롭 배터리, 온보드 컴퓨터, 전방 스테레오 카메라(`OAK-D Lite`)를 얹은 기본 본체입니다. | `5010` 모터, `7.0:1` 2분할 헤링본 유성감속기, `Ø66 mm` 4층 FOC 드라이버(`Board1 v1.1`)를 `Ø85×50 mm`에 묶은 핵심 관절 모듈입니다. | 상판 `Noah-ModPort-B`에 `5-DOF` 로봇팔이나 `SO-101` 어댑터를 볼트온으로 장착해 이동형 매니퓰레이터로 확장합니다. |

| 관절 구성 | 기본 공차중량 (`LiPo`) | `CadLearning` 3D 가이드 | 통합 문서 |
| :---: | :---: | :---: | :---: |
| **`12-DOF` QDD** (`3축 × 4다리`) | **`5.595 kg`** (`상한 ≤ 5.75 kg`) | **`14모듈 · 112스텝`** (`Fusion 360`) | **`64편`** (`Tier 1 9편 + Tier 2 55편`) |

```mermaid
flowchart LR
    P1["Phase 1: 관절 1호기 (PCB + 기어 + 펌웨어)"] --> P2["Phase 2: 3-DOF 다리 및 수직 지그"]
    P2 --> P3["Phase 3: 12-DOF 1515 본체 및 안전 PDB"]
    P3 --> P4["Phase 4: MuJoCo 트윈 및 보행/RL 제어"]
    P3 --> P5["Phase 5: 스테레오 비전 자율주행"]
    P3 --> P6["Phase 6: ModPort-B 5-DOF 로봇팔 확장"]
```

<details>
<summary>목표 형상 기구 구성 상세 보기 (NOMAD v2.4.0)</summary>

* **12-DOF QDD 4족 본체 (`Phase 3~5`)**: `COTS-A` `4× 200 mm` 블랙 `1515` 스켈레톤 케이지 + `P1-Int-B` 5종 독립 모듈(`-12 mm` 드롭 벨리, `±32 mm` 배터리 레일, `RPi 5`/`Jetson Orin Nano` 무개조 호환) + 전방 `150 mm` `Cam-B` 붐(`+270, 0, +18 mm`) + `Core-A` 어깨(`d1=39.0 mm`, 스탠스 `218 mm`, 전폭 `346 mm`) + `Calf-2 Aero` 유선형 카본-코어 정강이 + `Foot-A` `13`러그 타이어 `TPU 95A` 발(`R_out=14.0 mm`)
* **QDD 액추에이터 `Act-B` (`Phase 1A/1B`)**: `Rear_PCB_Cover`(`Z=0..11.5`, `30°/210°` 직각 인출 포켓) + `Ø66.0 mm` `Board1 v1.1`(직각 `XT30PW` + `PESD1CAN`) → `1B-4` 원통형 `Motor_Stator_Housing`(`Ø85/Ø79 × 19 mm`) + `5010 360KV` + `Ø32` 벨 플랜지 일체형 `Sun_12T` → `7.0:1` 2분할 헤링본(`Z=30.5..42.5`) → 일체형 3핀 `Carrier_Output_Hub` + 동심 `6810-2RS` (`50×65×7`) + `Core-A` 크라운 전면 캡(`Ø85×50 mm`, `Z_max=+52.0 mm` 파일럿, `≤ 275 g`)
* **상판 `Noah-ModPort-B` 로봇팔 확장 (`Phase 6`)**: 본체 상판 `ModPort-B`(`+30, 0, +52 mm`, `X=+10/+50` 크로스바 `M4` 직결)에 `Noah-Arm` 5-DOF 매니퓰레이터 또는 `SO-101` 어댑터 장착(후방 `AUX_XT30` Cold-Swap · `AUX_USB`)

</details>

---

## 전공·분야별 시작 & 기여 지도

Noah는 서로 다른 공학 전공이 **경계 계약([contracts/](contracts/README.md)) 하나로 독립 병렬 협업**하도록 설계되었습니다. 내 전공이나 관심 분야 행을 보고 바로 폴더를 열어 보세요.

| 전공 / 관심 분야 | 다루는 핵심 주제 | 바로 열어볼 폴더 · 가이드 | 부품 없는 시작 스텁 (`Zero-Wait`) | 지금 기여할 수 있는 PR 예시 |
| :--- | :--- | :--- | :--- | :--- |
| **기계 · 메카트로닉스 · 산업디자인** | 유성 헤링본 기어, `PA6-CF` 경량 링크, `HTD-3M` 벨트, `1515` 프레임, 로봇팔 외장 | [phase1b_actuator](cad/phase1b_actuator/guides/README.md) · [phase2_leg_jig](cad/phase2_leg_jig/guides/README.md)<br>[phase3_chassis](cad/phase3_chassis/guides/README.md) · [modules](cad/modules/guides/README.md)<br>[CadLearning 허브](cad/cadpilot/README.md) | [외곽 더미 `envelopes`](cad/envelopes/README.md)<br>H2D 공차 쿠폰<br>기어 치형 스크립트(`--verify`) | 링크 `STEP` 경량화, `3D` 프린팅 공차/조립 팁 보완, `Calf-2 Aero` / `ModPort` 확장 마운트, `CadLearning` 스텝 개선 |
| **전기 · 전자 · 전력전자** | `Ø66 mm` 4층 FOC PCB(`DRV8323RS`), 60V 3상 브리지, 션트 전류 센싱, `6S` 안전 PDB, 회생 브레이크 초퍼 | [hardware/easyeda](hardware/easyeda/README.md) · [HARDWARE_1A](docs/HARDWARE_1A_ACTUATOR_PCB.md)<br>[hardware/jlcpcb](hardware/jlcpcb/ORDER_GUIDE_JLCPCB.md) · [HARDWARE_3_PDB](docs/HARDWARE_3_SAFETY_PDB.md)<br>[pdb_estop_3](hardware/pdb_estop_3/guides/README.md) | EasyEDA Pro 회로/레이아웃<br>JLCPCB Gerber/BOM/CPL 패키지 | 대체 LCSC 소자 검증, PDB 열/전류 실측 리포트, 하니스 압착 가이드, `Board1` 노이즈·전원 무결성 개선 |
| **임베디드 · 컴퓨터공학** | `ESP32-S3` 6-PWM FOC, `SPI` 엔코더(`MT6701` CRC-6), `1 Mbps` MIT-CAN, 안전 FSM/워치독, `ros2_control` RT 통신 | [firmware/guides](firmware/actuator_esp32s3/guides/README.md) (`1C-0~7`)<br>[FIRMWARE_1C](docs/FIRMWARE_1C_ACTUATOR.md)<br>[noah_hardware](software/ros2_ws/src/noah_hardware/guides/README.md) · [leg_controller](software/leg_controller/bench_cli.py) | `grade.ps1 0` (Windows MSVC)<br>`grade.ps1 pio` (PlatformIO)<br>`noah_hardware` 내장 `vcan0~4` 데몬 | `1C` 유닛 테스트 보강, Linux `grade.sh`·CI 개선, `SocketCAN` 지연/지터 벤치마크, 드라이버 예외 처리 |
| **제어공학 · 로보틱스** | 3-DOF 정기구학/역기구학(`FK/IK`)·자코비안, QDD 임피던스 제어, 자세/VMC 트롯 보행, `MoveIt 2` 전신 피치 협조 | [noah_leg_controllers](software/ros2_ws/src/noah_leg_controllers/guides/README.md)<br>[noah_state_estimator](software/ros2_ws/src/noah_state_estimator/guides/README.md)<br>[noah_locomotion](software/ros2_ws/src/noah_locomotion/guides/README.md) · [noah_manipulation](software/ros2_ws/src/noah_manipulation/guides/README.md) | `vcan0~4` 가상 다리/본체<br>MuJoCo `5-파라미터` 동역학 트윈 | 상태추정(`IMU` EKF) 튜닝, 보행 게이트(Trot/Crawl) 안정화, 외란 회복 제어기, 전신 매니퓰레이션 플래너 |
| **AI · 강화학습 · 물리 시뮬레이션** | `URDF/Xacro ↔ MJCF` 동기화, 반사 관성(`armature`) 모델링, ONNX RL 보행 정책 학습 및 Sim-to-Real 전이 | [sim/mujoco](sim/mujoco/guides/README.md) · [SIM_4_MUJOCO_TWIN](docs/SIM_4_MUJOCO_TWIN.md)<br>[noah_locomotion](software/ros2_ws/src/noah_locomotion/guides/README.md) | 파라메트릭 `Xacro/MJCF`<br>MuJoCo 3.x 헤드리스 시뮬레이션 | 도메인 랜덤화 환경 추가, 험지/계단 지형 태스크, RL 학습 스켈레톤 및 ONNX 추론 검증기 |
| **컴퓨터비전 · 자율주행** | `OAK-D Lite` 스테레오 뎁스 캘리브레이션, 2.5D 지형 높이맵, 장애물 회피 및 `20 m` 실내 자율주행 | [noah_perception_nav](software/ros2_ws/src/noah_perception_nav/guides/README.md) | 내장 Mock `odom → base_link` 퍼블리셔<br>가상 뎁스 포인트클라우드 | 뎁스 노이즈 필터링, 높이맵 SLAM 연동, `1 kHz` 제어 루프와 비전 노드 간 CPU 격리 프로파일 |
| **시스템 · DevOps · 문서 · 번역** | 전 Phase 로드맵, 초보자 레고 가이드 보완, 다국어(`EN`) 번역, GitHub Actions 자동 검증 | [GUIDES_INDEX](docs/GUIDES_INDEX.md) · [ROADMAP](docs/ROADMAP.md)<br>[CONTRIBUTING](CONTRIBUTING.md) · [GUIDE_TEMPLATE](docs/GUIDE_AUTHORING_TEMPLATE.md) | Git / Python / `pytest`만으로 즉시 검증 가능 | 영문 번역(`README.en.md` 등), GitHub Actions CI 워크플로우, 트러블슈팅 사례·조립 사진 추가 |

> [!TIP]
> **트랙 간 충돌 없이 바로 시작하는 규칙**: 모든 트랙은 [contracts/system_params.yaml](contracts/system_params.yaml)과 3종 ICD([기구](contracts/icd_mechanical.md) · [전장/CAN](contracts/icd_electrical_can.md) · [ROS 2](contracts/icd_ros2_interfaces.md))를 공통 기준으로 삼습니다. 볼트원(`PCD Ø76/Ø32`), `ModPort` 격자(`40×40 M4`), CAN ID를 바꿔야 할 때만 제목에 `[ICD]`를 붙인 PR로 합의합니다.

---

## 처음이어도 바로 따라 하는 3단계

### STEP 1. 저장소 받기

내장 `CadLearning` 오버레이(`tools/cadlearning` 서브모듈)까지 함께 받으려면 `--recurse-submodules` 옵션을 붙여 클론합니다.

```powershell
# 권장: 내장 CadLearning 오버레이 서브모듈 포함 클론
git clone --recurse-submodules https://github.com/srain0626/Noah.git
cd Noah

# 이미 일반 clone을 했다면 서브모듈만 초기화
git submodule update --init --recursive
```

### STEP 2. 내 상황에 맞는 첫 트랙 고르기

| 지금 내 상황 | 추천 시작 경로 | 필요한 환경 |
| :--- | :--- | :--- |
| **일단 구경하고 전체 계획부터 보고 싶어요** | [1. 전체 그림과 부품 목록 훑어보기](#1-전체-그림과-부품-목록-훑어보기) | 브라우저 |
| **부품 없이 3D 모델링부터 배워보고 싶어요** | [2. 3D CAD 화면 안내 따라 하기](#2-3d-cad-화면-안내-따라-하기) | Windows 10/11, Fusion 360, Python 3.10+, Node.js 20+ |
| **코딩과 펌웨어부터 손으로 익혀보고 싶어요** | [3. 펌웨어 빈칸 채우며 자동 채점하기](#3-펌웨어-빈칸-채우며-자동-채점하기) | Python 3.10+ (`Stage 0`: Windows MSVC / 빌드: PlatformIO) |
| **PCB 발주나 다리·보행·로봇팔로 넘어가고 싶어요** | [4. PCB 설계/발주 및 Phase 2~6 바로 착수하기](#4-pcb-설계발주-및-phase-26-바로-착수하기) | EasyEDA Pro 또는 Ubuntu 24.04 + ROS 2 Jazzy |

#### 1. 전체 그림과 부품 목록 훑어보기

* **[docs/MASTER_PLAN.md](docs/MASTER_PLAN.md)**: 공차중량 `≤ 5.75 kg`, `7.0:1 / 10.5:1` 토크 예산, `Noah-ModPort-B`, `ROS 2 Jazzy` 설계 기준 정리
* **[docs/BOM_PHASE1_LEG.md](docs/BOM_PHASE1_LEG.md)** · **[docs/guides_phase0/README.md](docs/guides_phase0/README.md)**: Phase 1 부품 목록(BOM)과 개발환경 구축·ICD 검증 가이드(`GUIDE_0A~0C`)
* **[contracts/README.md](contracts/README.md)** · **[contracts/system_params.yaml](contracts/system_params.yaml)**: 전 트랙 공통 치수·전장·통신 단일 기준선(`v2.4.0`)

#### 2. 3D CAD 화면 안내 따라 하기

`CadLearning` (`CadPilot Overlay`)을 실행하면 Fusion 360 화면 위에 55자 이하 짧은 지시, 툴바/3D 좌표 마커, `Alt + G` 반투명 3D 실루엣이 바로 뜹니다. 전위 헤링본 기어처럼 까다로운 피처는 `[시범]` 버튼으로 생성해 본 뒤 `Ctrl + Z`로 되돌려 다시 연습할 수 있습니다.

* **다루는 트랙 (14모듈 112스텝)**: `ENV` (`env1`) · `1B` (`1b1~1b4`) · `2A` (`2a1~2a3`) · `3B` (`3b1~3b3`) · `6A` (`6a1~6a3`) — 전체 카탈로그는 [cad/cadpilot/README.md](cad/cadpilot/README.md)에 있습니다.

```powershell
# 1회 사전 빌드 및 Fusion 360 Add-In 자동 설치
python cad/cadpilot/build_all_recipes.py --setup --install-addin

# 14개 레시피 빌드 + 검증 + 첫 모듈(env1) 오버레이 실행
python cad/cadpilot/build_all_recipes.py --track all --sync-cadlearning --launch env1

# 헤링본 기어 치형 수식 및 벽두께 검산
python cad/phase1b_actuator/scripts/generate_noah_herringbone_gears.py --verify
```

문서 중심으로 따라 하려면 Phase 1B 액추에이터 가이드([cad/phase1b_actuator/guides/README.md](cad/phase1b_actuator/guides/README.md) · [docs/MECHANICAL_1B_ACTUATOR.md](docs/MECHANICAL_1B_ACTUATOR.md))를 함께 참고하세요.

#### 3. 펌웨어 빈칸 채우며 자동 채점하기

Phase 1C(`ESP32-S3` SimpleFOC + MIT-CAN)는 하드웨어 드라이버(`drivers/`)와 채점기(`grade.ps1`)가 갖춰져 있고, 핵심 로직(`include/core/*.h`, `software/leg_controller/*.py`)만 학습용 `TODO` / `___` 빈칸으로 비워 둔 구조입니다.

* `main` 브랜치에서는 핀맵·안전 불변식(`Stage 0`)만 통과하며, `Stage 1~5`와 호스트 테스트는 개인 작업 브랜치(`my-progress` 또는 제작 포크)에서 빈칸을 채운 뒤 통과합니다.

```powershell
# Stage 0 핀맵 및 안전 불변식 테스트 (Windows MSVC cl.exe / vcvars64.bat 필요)
.\firmware\actuator_esp32s3\grade.ps1 0
```

[firmware/actuator_esp32s3/guides/README.md](firmware/actuator_esp32s3/guides/README.md)의 **1C-0 ~ 1C-7** 순서를 따라 단계별로 채우고 채점합니다.

| 단계 | 배우고 구현하는 내용 | 자가 채점 명령 |
| :---: | :--- | :--- |
| `1C-1` | 아날로그 센서 (`VBUS`, `NTC`, 션트 전류) | `.\firmware\actuator_esp32s3\grade.ps1 1` |
| `1C-2` | SPI 프로토콜 (`DRV8323RS`, `MT6701` CRC-6) | `.\firmware\actuator_esp32s3\grade.ps1 2` |
| `1C-3` | MIT-CAN 8바이트 코덱 | `.\firmware\actuator_esp32s3\grade.ps1 3` |
| `1C-4` | QDD 임피던스 제어 및 열 디레이팅 | `.\firmware\actuator_esp32s3\grade.ps1 4` |
| `1C-5` | 안전 상태머신(FSM) 및 워치독 | `.\firmware\actuator_esp32s3\grade.ps1 5` |
| `1C-6` | PC 호스트 MIT-CAN 코덱 및 가상 QDD 벤치 | `python -m pytest software/leg_controller/tests -v` |

<details>
<summary>미리 반영된 1C-0 공용 인프라 패치 항목 보기</summary>

* `7.0:1 / 25 A / 6.0 Nm` 액추에이터 기본 상수 정렬
* `twai_can_esp32` RX ISR 기반 저지터 CAN 수신
* USB CLI 노드 ID 설정 (`id 1..15`)
* 아밍 시 `DRV8323` SPI 자동 재초기화 및 `max_phase_abs_a` SW 과전류 보호(OCP)

</details>

#### 4. PCB 설계/발주 및 Phase 2~6 바로 착수하기

* **Phase 1A FOC PCB (`Board1 v1.1`, `Ø66 mm` 4층)**: 직접 설계는 [hardware/easyeda/README.md](hardware/easyeda/README.md) (`GUIDE_1A1~1A5`), 즉시 발주는 [hardware/jlcpcb/ORDER_GUIDE_JLCPCB.md](hardware/jlcpcb/ORDER_GUIDE_JLCPCB.md)와 [docs/HARDWARE_1A_ACTUATOR_PCB.md](docs/HARDWARE_1A_ACTUATOR_PCB.md), AI 연동 자동화는 [docs/EASYEDA_AI_AUTOMATION.md](docs/EASYEDA_AI_AUTOMATION.md)에서 확인합니다.
* **Phase 2 ~ 6 (`Ubuntu 24.04 LTS + ROS 2 Jazzy + PREEMPT_RT 권장`)**: 선행 하드웨어 없이도 독립 스텁으로 착수할 수 있습니다.

| 단계 / 트랙 | 다루는 내용 | 가이드 및 실행 허브 |
| :---: | :--- | :--- |
| **ENV** | 외곽 더미 엔벨로프 | [엔벨로프 안내](cad/envelopes/README.md) · [`CadLearning (env1)`](cad/envelopes/cadpilot/README.md) |
| **Phase 2** | 3-DOF 다리 · 수직 지그 · SocketCAN · 호밍/점프 | [다리/지그 가이드](cad/phase2_leg_jig/guides/README.md) · [`CadLearning (2a1~2a3)`](cad/phase2_leg_jig/cadpilot/README.md) · [`noah_hardware`](software/ros2_ws/src/noah_hardware/guides/README.md) · [`noah_leg_controllers`](software/ros2_ws/src/noah_leg_controllers/guides/README.md) |
| **Phase 3** | 6S 안전 PDB · 12-DOF 섀시 · RPi 5 RT · 상태추정 | [안전 PDB 레퍼런스](docs/HARDWARE_3_SAFETY_PDB.md) · [`pdb_estop_3`](hardware/pdb_estop_3/guides/README.md) · [몸통/ModPort 가이드](cad/phase3_chassis/guides/README.md) · [`CadLearning (3b1~3b3)`](cad/phase3_chassis/cadpilot/README.md) · [`noah_state_estimator`](software/ros2_ws/src/noah_state_estimator/guides/README.md) |
| **Phase 4** | MuJoCo 3.x 트윈 · 자세/VMC Trot/ONNX RL | [MuJoCo 트윈 레퍼런스](docs/SIM_4_MUJOCO_TWIN.md) · [`sim/mujoco`](sim/mujoco/guides/README.md) · [`noah_locomotion`](software/ros2_ws/src/noah_locomotion/guides/README.md) |
| **Phase 5** | 스테레오 뎁스 지형맵 · 실내 자율주행 | [`noah_perception_nav`](software/ros2_ws/src/noah_perception_nav/guides/README.md) |
| **Phase 6** | `Noah-Arm` / `SO-101` 어댑터 · `MoveIt 2` 전신 협조 | [확장 모듈 가이드](cad/modules/guides/README.md) · [`CadLearning (6a1~6a3)`](cad/modules/cadpilot/README.md) · [`noah_manipulation`](software/ros2_ws/src/noah_manipulation/guides/README.md) |

### STEP 3. 협업 및 PR 기여 방식

* **메인 가이드 레포 (`srain0626/Noah` `main`)**: 공개 스타터 키트(`TODO` 빈칸 유지)·경계 계약(`contracts/`)·가이드·검증된 하드웨어와 `STEP`만 유지합니다.
* **내 학습 브랜치 · 팀 제작 레포 (`my-progress` / `Org Fork` / `Use this template`)**: 개인 `TODO` 풀이 답안, 실물 개체별 캘리브레이션, 현장 튜닝은 분리된 브랜치/제작 레포에서 진행합니다.
* **업스트림 가이드 PR-Back**: Phase 0~6 제작 중 새로 쓰거나 보완한 가이드, 트러블슈팅, 공용 버그 수정·기구/SW 개선분은 개인 답안을 분리해 `main`으로 PR 기여해 주세요 ([AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md), [PR 템플릿](.github/PULL_REQUEST_TEMPLATE.md)).

> [!IMPORTANT]
> **실물 전원·모터 안전 확인**: 24V 배터리와 고토크 액추에이터를 다루므로 실물 전원 인가 전에는 반드시 [SECURITY.md](SECURITY.md)의 안전 기준(`VBUS < 6 V` 아밍 차단, `200 ms` CAN 워치독, `75~90 °C` 열 디레이팅, E-Stop 연동 `> 28.5 V` 회생 클램프)을 먼저 확인하세요.

---

## 하드웨어 없이 돌려보는 검증

실물 부품이 없어도 아래 명령으로 저장소 정합성과 설계 수치를 즉시 확인할 수 있습니다.

| 대상 | 명령어 | 요구 도구 | `main` 브랜치 기본 결과 |
| :--- | :--- | :--- | :--- |
| **전 트랙 `CadPilot` & ICD** | `python -m pytest cad/cadpilot/test_recipes_icd.py -v` | Python 3.10+, `pytest`, `pyyaml` | **즉시 통과 (26 passed)** |
| **헤링본 기어 치형·간극** | `python cad/phase1b_actuator/scripts/generate_noah_herringbone_gears.py --verify` | Python 3.10+ | **즉시 통과 (exit 0)** |
| **펌웨어 Stage 0 불변식** | `.\firmware\actuator_esp32s3\grade.ps1 0` | Windows MSVC (`cl.exe` / `vcvars64.bat`) | **즉시 통과 (`1~5`는 `TODO` 풀이 후)** |
| **ESP32-S3 펌웨어 빌드** | `.\firmware\actuator_esp32s3\grade.ps1 pio` | PlatformIO (`pio`) | **빌드 확인 (`TODO` 풀이 전 심볼/링커 검증)** |
| **PC MIT-CAN 호스트 벤치** | `python -m pytest software/leg_controller/tests -v` | Python 3.10+, `pytest` | **`TODO` 빈칸 풀이 후 통과** (`my-progress`/제작 포크) |

---

## 프로젝트 구조 및 진행 현황

```text
Noah/
├── contracts/   # 모든 트랙이 맞추는 공통 치수·전장·통신 기준 (ICD 4종)
├── docs/        # 전체 마스터 플랜, 로드맵, 부품 목록(BOM), 가이드 허브
├── hardware/    # 모터 드라이버 PCB(Board1 v1.1) & 안전 배전 보드(PDB)
├── cad/         # Fusion 360 3D 모델링 가이드 & CadLearning 레시피
├── firmware/    # ESP32-S3 액추에이터 펌웨어 학습 키트 & 자동 채점기
├── software/    # PC 단품 벤치 CLI & ROS 2 Jazzy 제어 패키지 8종
├── sim/         # MuJoCo 3.x 4족보행 디지털 트윈 모델
└── tools/       # 내장 CadLearning 오버레이 서브모듈
```

<details>
<summary>세부 디렉터리 및 기준 문서 전체 목차 보기</summary>

| 경로 | 무엇이 들어 있나요? |
| :--- | :--- |
| [contracts/](contracts/README.md) | **병렬 개발 경계 계약 (ICD 4종)**: `system_params.yaml` (`v2.4.0`), 기구 플랜지(`PCD Ø76/Ø32`), 안전 전장/CAN, ROS 2 5-파라미터 규격 |
| [AGENTS.md](AGENTS.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) | 공동 개발 및 업스트림 PR 헌장, 병렬 트랙별 기여 절차([PR 템플릿](.github/PULL_REQUEST_TEMPLATE.md)), 고전압·회생제동 안전 정책 |
| [docs/GUIDES_INDEX.md](docs/GUIDES_INDEX.md) · [docs/GUIDE_AUTHORING_TEMPLATE.md](docs/GUIDE_AUTHORING_TEMPLATE.md) | **전 Phase (0~6) 통합 가이드 허브** (Tier 1 레퍼런스 **9편** · Tier 2 실습 가이드 **55편** · `CadLearning` **14모듈**) 및 집필 표준 |
| [docs/MASTER_PLAN.md](docs/MASTER_PLAN.md) · [docs/ROADMAP.md](docs/ROADMAP.md) | 전체 시스템 사양서(`v2.4.0`), Phase 0~6 정량 합격 게이트(DoD) 및 오픈 기여 트랙 |
| [docs/HARDWARE_1A_ACTUATOR_PCB.md](docs/HARDWARE_1A_ACTUATOR_PCB.md) · [docs/MECHANICAL_1B_ACTUATOR.md](docs/MECHANICAL_1B_ACTUATOR.md) · [docs/FIRMWARE_1C_ACTUATOR.md](docs/FIRMWARE_1C_ACTUATOR.md) | 액추에이터 단품 3대 Tier 1 레퍼런스 (1A FOC PCB · 1B 헤링본 기구 · 1C ESP32-S3 펌웨어) |
| [docs/HARDWARE_3_SAFETY_PDB.md](docs/HARDWARE_3_SAFETY_PDB.md) · [docs/SIM_4_MUJOCO_TWIN.md](docs/SIM_4_MUJOCO_TWIN.md) | Phase 3 6S 회생 브레이크 안전 PDB 및 Phase 4 MuJoCo 3.x 5-파라미터 디지털 트윈 레퍼런스 |
| [hardware/easyeda/](hardware/easyeda/README.md) · [hardware/jlcpcb/](hardware/jlcpcb/ORDER_GUIDE_JLCPCB.md) · [hardware/pdb_estop_3/](hardware/pdb_estop_3/README.md) | `Board1 v1.1` 회로/레이아웃 가이드, Direct Bridge 확장, JLCPCB 발주 패키지, `5-Branch` 안전 PDB |
| [cad/cadpilot/](cad/cadpilot/README.md) · `tools/cadlearning/` | **`CadLearning` (`CadPilot Overlay`) 허브 & 내장 서브모듈**: 전 트랙 14모듈(112스텝) 인터랙티브 CAD 빌더·검증(`26` pytest)·자동 부트스트랩 |
| [cad/phase1b_actuator/](cad/phase1b_actuator/README.md) ([cadpilot/](cad/phase1b_actuator/cadpilot/README.md)) | `[Track 1B]` `7.0:1` 헤링본 액추에이터 가이드, 파라메트릭 기어 스크립트, `1B-1~4` CadPilot 레시피 |
| [cad/envelopes/](cad/envelopes/README.md) · [cad/phase2_leg_jig/](cad/phase2_leg_jig/README.md) · [cad/phase3_chassis/](cad/phase3_chassis/README.md) · [cad/modules/](cad/modules/README.md) | `[ENV / Track 2 / 3 / 6-CAD]` 외곽 더미 엔벨로프, 3-DOF 다리·수직 지그, 몸통(`1515`·`ModPort-B`·`Cam-B`), 상판 로봇팔 CAD & 각 트랙 `cadpilot/` |
| [firmware/actuator_esp32s3/](firmware/actuator_esp32s3/platformio.ini) · [software/leg_controller/](software/leg_controller/bench_cli.py) | `[Track 1C]` ESP32-S3 SimpleFOC + MIT-CAN 펌웨어, `grade.ps1`, `GUIDE_1C0~1C7`, PC 단품 벤치 CLI |
| [software/ros2_ws/](software/ros2_ws/README.md) · [sim/mujoco/](sim/mujoco/README.md) | `[Track 2B ~ 6-SW]` **ROS 2 Jazzy (`ros2_control`)** 8개 표준 패키지 및 MuJoCo 3.x 디지털 트윈 |

</details>

### 현재 진행 현황 (`Phase 0 ~ 6`)

| Phase | 핵심 목표 | 현재 상태 |
| :---: | :--- | :---: |
| **Phase 0** | 체급(`≤ 5.75 kg`, 공칭 `5.595 kg`) · `contracts/` 4종 ICD · BOM · 개발환경 가이드(`0A~0C`) | **완료 (`v2.4.0`)** |
| **Phase 1A** | `Ø66 mm` 4층 FOC 드라이버 PCB (`Board1 v1.1`, DRC `0건`, JLCPCB 패키지) | **완료 (`v1.1`)** |
| **Phase 1B** | `7.0:1` 전위 헤링본 QDD 기구 · `1B-4` 스테이터 하우징 · `CadLearning` 4모듈(`1b1~1b4`) | **가이드·레시피 완료 / 출력 대기** |
| **Phase 1C** | `ESP32-S3` SimpleFOC + MIT-CAN 스타터 키트 · `1C-0` 패치 · `1C-0~7` 가이드 | **인프라·가이드 완료 / 실물 대기** |
| **Phase 2 ~ 6** | `Calf-2 Aero`·`13`러그 발 · 12-DOF 본체/`pdb_estop_3` · MuJoCo/RL · 비전 · `Noah-Arm` · `CadLearning` 10모듈 | **가이드·14모듈 레시피·26종 ICD 테스트 완료** |

<details>
<summary>확정 시스템 사양 전체 보기 (NOMAD v2.4.0)</summary>

| 시스템 항목 | 확정 제원 ([contracts/system_params.yaml](contracts/system_params.yaml) `v2.4.0`) |
| :--- | :--- |
| **체급 / 탑재량** | 공차중량 **`5.595 kg` (`LiPo`) / `5.665 kg` (`21700`)** (`≤ 5.75 kg`) · 동적 보행 탑재 **`≤ 1.15 kg`** (`Gross ≤ 6.90 kg`) · 정적 매니퓰레이션 탑재 **`≤ 1.60 kg`** (`Gross ≤ 7.35 kg`) |
| **섀시 / 기구 치수** | `COTS-A` `4× 200 mm` `1515` 케이지 · 고관절 `408×140 mm`(`Hip_AA ±204, ±70`) · 스탠스 `218 mm`(보행 트림 `190 mm`) · 전폭 `346 mm` · 기구학적 서기 높이 **`226.3 mm` (`Knee=-90°`) / `262.1 mm` (`-70°`)** |
| **QDD 액추에이터 (`Act-B`)** | 후방 샤프트 `5010 360KV` + **`7.0:1` 전위 헤링본 1단 유성**(`12/30/72`, $m_t=0.90\text{ mm}, \beta=22^\circ, x_{n,s}=+0.28$, `Z=+37.5` 2분할 링, 벨 직결 `Sun 12T`, `MR105ZZ ×2`, 동심 **`6810-2RS` (`50×65×7`)**), **`Ø85×50 mm`**(`Z_max=+52.0 mm` 파일럿), `≤ 275 g` (`~268 g`), 연속/피크 **`1.54 / 3.85 Nm`**, 반사관성 `0.00137 kg·m²` |
| **어깨·정강이 (`Core-A`/`Calf-2 Aero`)** | `[Hip \| 28 mm 코어 \| Knee]` 동축 + `Core-A` 일체형 크라운(`d1=39.0 mm`) + `6808-2RS` 외측 허브 + **`HTD-3M 405-3M`**(`20T:30T`, `10.5:1`, 연속/피크 **`2.19 / 5.49 Nm`**, 반사관성 `0.00309 kg·m²`) + **`Calf-2 Aero`**(`L1=L2=160 mm`, 유선형 `PA6-CF` 에어로 쉘·`3×` 트러스 포켓 + 내부 `Ø14×12×100` 3K 카본 코어) + **`Foot-A`**(`13`러그 타이어 트레드 `R=14 mm` `TPU 95A`) |
| **드라이버 PCB / 안전 한계** | `Ø66.0 mm` 4층 `Board1 v1.1`: `ESP32-S3-WROOM-1-N8` + `DRV8323RSRGZR` (`0x0243`, `ENC_CS=GPIO21`) + `AON6262E ×6` + `5 mΩ ×3` + `MT6701CT-ACD-R` + `SN65HVD230DR` + `PESD1CAN,215` + 직각 `XT30PW` · **`VBUS < 6 V` 아밍 차단, `200 ms` CAN 워치독, `75~90 °C` 열 디레이팅** |
| **온보드 연산 / CAN** | **Raspberry Pi 5** 90° 횡배치 (`Jetson Orin Nano` 무개조 호환, **ROS 2 Jazzy `ros2_control`**) + **`4+1` 채널 `1 Mbps` CAN** (`can0~can3` 다리 `1 kHz` + `can4` 상판 확장) |
| **전원 / 안전 배전** | `P1-Int-B` `-12 mm` 유니버설 드롭 벨리(`Z_bot=-57.5 mm`, `±32 mm` 배터리 레일 `44.6%` 모멘트 상쇄) + `45 A` 퓨즈 + **E-Stop 연동 `> 28.5 V` 브레이크 초퍼(`VBUS < 30.5 V`)** + 듀얼 `5V` 벅 |
| **상판 `Noah-ModPort-B`** | `mount_top_front (+30, 0, +52 mm)` `80×80 mm` 도킹면 (`40×40 mm M4 ≤ 6 mm`, `2× Ø5 H7` 핀) + 후방 `E-Stop`·`AUX_XT30` Cold-Swap(`24V 15A`)·`AUX_USB` + 전방 `150 mm` `Cam-B` 붐(`+270, 0, +18 mm`) |

</details>
