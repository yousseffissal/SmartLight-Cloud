<<<<<<< HEAD
# SmartLight-Cloud

**Smart Lighting System (SLS) — Cloud Computing & Artificial Intelligence**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![YOLOv8](https://img.shields.io/badge/YOLOv8-00A696?style=flat-square)
![Microsoft Azure](https://img.shields.io/badge/Microsoft_Azure-0078D4?style=flat-square)
![Azure AI Vision](https://img.shields.io/badge/Azure_AI_Vision-7546B4?style=flat-square)
![Version](https://img.shields.io/badge/Version-v.1.0.5-302D84?style=flat-square)

[![Live Demo](https://img.shields.io/badge/Live_Demo-Visit_Website-008A99?style=flat-square&logo=vercel&logoColor=white)](https://smart-lighting-system-seven.vercel.app/)
=======
<div align="center">

<img src="docs/assets/readme/banner.png" alt="SmartLight-Cloud — Smart Lighting System" width="100%">

<table width="100%">
  <tr>
    <td width="20%" align="center" valign="middle">
      <img src="docs/assets/readme/universite-hassan-1.png" alt="Hassan First University" width="112">
    </td>
    <td width="60%" align="center" valign="middle">
      <h2>Smart Lighting System</h2>
      <strong>Hassan First University</strong><br>
      <strong>Faculty of Sciences and Techniques of Settat</strong><br><br>
      Academic project — Cloud Computing &amp; Artificial Intelligence<br><br>
      <strong>Supervised by M. Abdellah Ezzati</strong>
    </td>
    <td width="20%" align="center" valign="middle">
      <img src="docs/assets/readme/fst-settat.png" alt="Faculty of Sciences and Techniques of Settat" width="112">
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white" alt="OpenCV">
  <img src="https://img.shields.io/badge/YOLOv8-008A99?style=for-the-badge" alt="YOLOv8">
  <br>
  <img src="https://img.shields.io/badge/Microsoft_Azure-0078D4?style=for-the-badge" alt="Microsoft Azure">
  <img src="https://img.shields.io/badge/Azure_AI_Vision-7546B4?style=for-the-badge" alt="Azure AI Vision">
  <a href="https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.5"><img src="https://img.shields.io/badge/Version-v.1.0.5-302D84?style=for-the-badge" alt="Version v.1.0.5"></a>
</p>

[![Live Demo](https://img.shields.io/badge/Live_Demo-Visit_Website-008A99?style=for-the-badge&logo=vercel&logoColor=white)](https://smart-lighting-system-seven.vercel.app/)

[Overview](#1-project-overview) · [Team](#2-project-team) · [Live Demo](#3-live-demo) · [Architecture](#5-system-architecture-and-technologies) · [Installation](#7-getting-started) · [Experiments](#10-performance-experiments)

</div>

---

<details>
<summary><strong>Table of contents</strong></summary>

- [1. Project overview](#1-project-overview)
- [2. Project team](#2-project-team)
- [3. Live Demo](#3-live-demo)
- [4. Project evolution](#4-project-evolution)
- [5. System architecture and technologies](#5-system-architecture-and-technologies)
- [6. Git versions and branches](#6-git-versions-and-branches)
- [7. Getting started](#7-getting-started)
- [8. Run previous versions](#8-run-previous-versions)
- [9. Monitoring and results](#9-monitoring-and-results)
- [10. Performance experiments](#10-performance-experiments)
- [11. YOLOv8 vs. Azure AI Vision](#11-yolov8-vs-azure-ai-vision)
- [12. Project structure](#12-project-structure)
- [13. Limitations and future work](#13-limitations-and-future-work)

</details>

---

## 1. Project overview
>>>>>>> a27f9ab (Added a more organized readme file to the project)

SmartLight-Cloud is an academic project exploring **intelligent public lighting through computer vision and cloud computing**. The system captures images from video sources, detects and counts people, and collects performance metrics to support lighting decisions based on pedestrian activity.

The project progressively evolves from local image processing to a distributed multi-camera architecture on Microsoft Azure, and finally to an external cloud-based AI detection service.

> The people count is intended as an input to adaptive lighting. This repository focuses on detection, communication, monitoring and architecture evaluation rather than direct control of physical streetlights.

<<<<<<< HEAD
## 🌐 Live Demo

**[Explore the Smart Lighting System Dashboard](https://smart-lighting-system-seven.vercel.app/)**

An interactive web application built to present experimental results, performance charts, comparative analyses, illustrative data, and key conclusions from the different stages of the project.
The dashboard also includes a practical simulation of an adaptive smart lighting system.

<p align="center">
  <a href="https://smart-lighting-system-seven.vercel.app/">
    <img src="material/Website.png" alt="Smart Lighting System Dashboard" width="95%">
  </a>
</p>

## Table of contents

- [Live Demo](#-live-demo)
- [Project objectives](#project-objectives)
- [Project evolution](#project-evolution)
- [Git versions and branches](#git-versions-and-branches)
- [System architecture](#system-architecture)
- [Getting started](#getting-started)
- [Run previous versions](#run-previous-versions)
- [Monitoring and results](#monitoring-and-results)
- [Performance experiments](#performance-experiments)
- [YOLOv8 vs. Azure AI Vision](#yolov8-vs-azure-ai-vision)
- [Project structure](#project-structure)
- [Limitations and future work](#limitations-and-future-work)
- [Project team](#project-team)

## Project objectives
=======
### Project objectives
>>>>>>> a27f9ab (Added a more organized readme file to the project)

Traditional lighting systems often operate at a fixed intensity, regardless of pedestrian activity. SLS investigates how computer vision can provide occupancy information for more adaptive lighting.

- Detect and count people automatically using computer vision.
- Support YouTube live streams and IP cameras (RTSP), with screen capture in earlier versions.
- Offload image processing to a cloud virtual machine.
- Manage multiple cameras with configurable capture intervals.
- Recover automatically from camera connection failures.
- Measure latency, CPU, RAM, network usage and processing capacity.
- Compare local YOLO inference with Azure AI Vision.
- Provide reusable experimental results for future lighting applications.

<<<<<<< HEAD
## Project evolution
=======
## 2. Project team

**Faculty of Sciences and Techniques of Settat — Hassan First University**

Academic project in Cloud Computing and Artificial Intelligence.

| Role | Name |
| --- | --- |
| Student | Youssef Fissal |
| Student | Oussama Ait Mendil |
| Supervisor | M. Abdellah Ezzati |

## 3. Live Demo

**[Explore the Smart Lighting System Dashboard](https://smart-lighting-system-seven.vercel.app/)**

An interactive web application built to present experimental results, performance charts, comparative analyses, illustrative data, and key conclusions from the different stages of the project.
The dashboard also includes a practical simulation of an adaptive smart lighting system.

<p align="center">
  <a href="https://smart-lighting-system-seven.vercel.app/">
    <img src="material/Website.png" alt="Smart Lighting System Dashboard" width="95%">
  </a>
</p>

## 4. Project evolution
>>>>>>> a27f9ab (Added a more organized readme file to the project)

### Part 1 — Local image processing

The first version uses Python, OpenCV and YOLOv8n to capture and analyse images locally. Three acquisition methods are supported: YouTube Live, an IP camera over RTSP, and desktop screen capture.

The first implementation stores captured JPEG images and annotated detections on disk. Later versions process frames in memory, avoiding unnecessary image files while keeping numerical results in CSV files.

### Part 2 — Processing on an Azure virtual machine

Image acquisition remains on the client, while YOLO inference is moved to an Ubuntu VM hosted on Azure. Two TCP channels separate image processing from monitoring:

| Port | Purpose |
| --- | --- |
| TCP 5001 | Image transmission and detection results |
| TCP 5002 | Resource monitoring data |
| TCP 22 | SSH administration of the VM |

The server remains available for new client connections after a client disconnects. The monitoring listener starts with the server, and resource collection starts automatically when the monitoring client connects. Performance data can be analysed after an experiment.

### Part 3 — Multi-camera architecture

Each camera receives a unique identifier and can be configured dynamically. A bounded frame queue and a pool of communication workers allow concurrent image transmission. The YOLO model is shared on the server and protected by a lock to prevent conflicting inference operations.

Camera reconnection is handled automatically. A failure affecting one camera does not stop the other cameras. Availability events are recorded in a CSV file.

An additional benchmark branch isolates camera acquisition and external network effects by running both the client and server on the VM using a fixed sample image.

### Part 4 — Azure AI Vision

The latest version retains the multi-camera architecture, TCP channels, logging and monitoring system. Instead of running YOLO on the VM, the server sends JPEG images to Azure AI Vision through HTTPS.

The service returns a JSON response containing person detections and descriptive tags. The server counts detections with a confidence of at least 0.5 and returns the results to the client.

This unloads inference work from the virtual machine and introduces a managed AI service, while also introducing network latency, service quotas and potential API costs.

<<<<<<< HEAD
## Git versions and branches
=======
## 5. System architecture and technologies

### Latest architecture — Azure AI Vision

<p align="center">
  <img src="docs/assets/readme/architecture.png" alt="Distributed system architecture: local cameras, frame queue, worker pool, Azure VM, monitoring and Azure AI Vision" width="100%">
</p>

<details>
<summary>View the detailed Mermaid architecture</summary>

```mermaid
flowchart LR
    subgraph Client["Local client"]
        C1["Camera 1"]
        C2["Camera 2"]
        CN["Camera N"]
        Q["Bounded frame queue"]
        W["Communication worker pool"]
        M["Monitoring client"]
        C1 --> Q
        C2 --> Q
        CN --> Q
        Q --> W
    end
    subgraph VM["Azure virtual machine"]
        S["Image server"]
        A["Azure Vision API client"]
        R["Person count and tags"]
        MON["Resource monitor"]
        S --> A
        R --> S
    end
    V["Azure AI Vision"]
    W -->|"TCP 5001 - JPEG + metadata"| S
    A -->|"HTTPS 443 - JPEG"| V
    V -->|"JSON detections + tags"| R
    S -.->|"TCP 5001 - results"| W
    M <-->|"TCP 5002"| MON
    W --> CSV["CSV results"]
    M --> CSV
    classDef camera fill:#E3F5F3,stroke:#008A99,color:#134C54
    classDef cloud fill:#DDEEFF,stroke:#1672BA,color:#163C63
    classDef worker fill:#FFF0D9,stroke:#D98A15,color:#67430D
    classDef vision fill:#F0E8FB,stroke:#7546B4,color:#39236A
    class C1,C2,CN,Q camera
    class S,A,R,MON cloud
    class W worker
    class V vision
```

</details>

The optimised YOLO version uses the same client-side worker pool but performs model inference directly on the VM rather than calling Azure AI Vision.### Technology stack

<table width="100%">
  <tr>
    <td width="50%" valign="top">
      <h3>Computer vision</h3>
      <p><img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"> <img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white" alt="OpenCV"></p>
      <p>Frame acquisition, image encoding, preprocessing and numerical results.</p>
    </td>
    <td width="50%" valign="top">
      <h3>AI detection</h3>
      <p><img src="https://img.shields.io/badge/YOLOv8-008A99?style=for-the-badge" alt="YOLOv8"> <img src="https://img.shields.io/badge/Azure_AI_Vision-7546B4?style=for-the-badge" alt="Azure AI Vision"></p>
      <p>Local model inference or managed person detection through a cloud API.</p>
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>Cloud & networking</h3>
      <p><img src="https://img.shields.io/badge/Microsoft_Azure-0078D4?style=for-the-badge" alt="Microsoft Azure"> <img src="https://img.shields.io/badge/Ubuntu-E95420?style=for-the-badge&logo=ubuntu&logoColor=white" alt="Ubuntu"></p>
      <p>Virtual machine, TCP image and monitoring channels, HTTPS Vision API.</p>
    </td>
    <td valign="top">
      <h3>Monitoring & analytics</h3>
      <p><img src="https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="pandas"> <img src="https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white" alt="NumPy"></p>
      <p>CSV metrics, psutil resource monitoring, matplotlib visualisation and experiment analysis.</p>
    </td>
  </tr>
</table>

| Technical concept | Application in SLS |
| :--- | :--- |
| Client–server architecture | Separates acquisition from cloud processing. |
| Concurrent workers | Transmit frames from multiple cameras. |
| Bounded queue | Limits pending work and exposes overload. |
| Automatic reconnection | Isolates source failures and records availability. |
| Instrumentation | Measures processing and end-to-end latency, system resources and throughput. |
| Cloud AI service | Offloads inference through an HTTPS API. |

## 6. Git versions and branches
>>>>>>> a27f9ab (Added a more organized readme file to the project)

The repository contains **six version tags** and **five branches**, including `main`. Tags preserve project milestones, while branches contain development and experiment-specific implementations.

### Version history — Tags

| Tag | Description |
| --- | --- |
| [`v.1.0.0`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.0) | Local processing with captured and annotated images saved on disk |
| [`v.1.0.1`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.1) | Local in-memory image processing |
| [`v.1.0.2`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.2) | Initial client-server architecture and local tests |
| [`v.1.0.3`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.3) | Cloud processing and resource monitoring |
| [`v.1.0.4`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.4) | Initial multi-camera management |
| [`v.1.0.5`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.5) | Multi-camera processing with Azure AI Vision |

### Development branches

| Branch | Purpose |
| --- | --- |
| [`main`](https://github.com/yousseffissal/SmartLight-Cloud/tree/main) | Latest integrated version of the system |
| [`v.1.0.3-updated`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.3-updated) | Updated cloud monitoring implementation |
| [`v.1.0.4-optimized`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.4-optimized) | Multi-camera architecture with concurrent communication workers |
| [`v.1.0.4-benchmark`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.4-benchmark) | Controlled load tests on the Azure VM |
| [`v.1.0.5-azure-vision`](https://github.com/yousseffissal/SmartLight-Cloud/tree/v.1.0.5-azure-vision) | Azure AI Vision integration and YOLO comparison |

### Navigate between versions

Clone the repository and fetch all remote branches and tags:

```bash
git clone https://github.com/yousseffissal/SmartLight-Cloud.git
cd SmartLight-Cloud
git fetch --all --tags
git tag --list
git branch -a
```

To inspect an old version without changing the branch history:

```bash
git switch --detach v.1.0.0
```

To work on a specific development branch:

```bash
git switch v.1.0.3-updated
git switch v.1.0.4-optimized
git switch v.1.0.4-benchmark
git switch v.1.0.5-azure-vision
```

Run only the command matching the experiment you want to reproduce. To return to the latest version:

```bash
git switch main
git pull --ff-only origin main
```

To modify an old tag without altering the original milestone:

```bash
git switch -c experiment-from-v1.0.0 v.1.0.0
```

> Commit or stash local modifications before switching. Reinstall the dependencies and check the corresponding `.env.example` after changing versions, because configuration and scripts evolve between milestones.

<<<<<<< HEAD
## System architecture

### Latest architecture — Azure AI Vision

```mermaid
flowchart LR
    subgraph Client["Local client"]
        C1["Camera 1"]
        C2["Camera 2"]
        CN["Camera N"]
        Q["Bounded frame queue"]
        W["Communication worker pool"]
        M["Monitoring client"]
        C1 --> Q
        C2 --> Q
        CN --> Q
        Q --> W
    end
    subgraph VM["Azure virtual machine"]
        S["Image server"]
        A["Azure Vision API client"]
        R["Person count and tags"]
        MON["Resource monitor"]
        S --> A
        R --> S
    end
    V["Azure AI Vision"]
    W -->|"TCP 5001 - JPEG + metadata"| S
    A -->|"HTTPS 443 - JPEG"| V
    V -->|"JSON detections + tags"| R
    S -.->|"TCP 5001 - results"| W
    M <-->|"TCP 5002"| MON
    W --> CSV["CSV results"]
    M --> CSV
    classDef camera fill:#E3F5F3,stroke:#008A99,color:#134C54
    classDef cloud fill:#DDEEFF,stroke:#1672BA,color:#163C63
    classDef worker fill:#FFF0D9,stroke:#D98A15,color:#67430D
    classDef vision fill:#F0E8FB,stroke:#7546B4,color:#39236A
    class C1,C2,CN,Q camera
    class S,A,R,MON cloud
    class W worker
    class V vision
```

The optimised YOLO version uses the same client-side worker pool but performs model inference directly on the VM rather than calling Azure AI Vision.

## Getting started
=======
## 7. Getting started
>>>>>>> a27f9ab (Added a more organized readme file to the project)

### 1. Prerequisites

- Python 3 and pip
- Git
- An Azure VM running Ubuntu for cloud experiments
- An Azure AI Vision endpoint and API key for the latest service-based version
- A reachable YouTube or RTSP video source (desktop access for screen capture in the earlier local version)

The available dependencies, including OpenCV, Ultralytics, NumPy, pandas, psutil, matplotlib, yt-dlp and requests, are defined in `requirements.txt`.

### 2. Local setup — Windows PowerShell

```powershell
git clone https://github.com/yousseffissal/SmartLight-Cloud.git
cd SmartLight-Cloud
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If the local PowerShell policy prevents virtual environment activation, use the process-scoped policy for the current terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### 3. Configure the Azure VM

Create a Linux virtual machine in Azure and configure SSH access using a private key. Connect from the client:

```powershell
ssh -i "C:\path\to\private-key.pem" username@VM_PUBLIC_IP
```

On the Ubuntu VM:

```bash
git clone https://github.com/yousseffissal/SmartLight-Cloud.git
cd SmartLight-Cloud
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Configure the Azure network security group and VM firewall to permit TCP 5001 and 5002 **only from trusted client addresses or a private network**. Restrict SSH access as well. Ensure the VM can reach the Vision endpoint over HTTPS.

### 4. Configure environment variables

Edit `.env` on both the client and server as appropriate.

**Client example:**

```dotenv
SOURCE_TYPE=youtube
YOUTUBE_URL=YOUR_VIDEO_URL
YOUTUBE_FORMAT=232
DENO_PATH=
SLS_RTSP_URL=

CAPTURE_INTERVAL=5
CAMERA_COUNT=3
SLS_WORKERS=4

SERVER_HOST=VM_PUBLIC_IP
SERVER_PORT=5001
MONITOR_PORT=5002
```

| Variable | Description |
| --- | --- |
| `SOURCE_TYPE` | `youtube` or `rtsp` in the current multi-camera registry; `screen` in earlier versions |
| `YOUTUBE_URL` / `YOUTUBE_FORMAT` | YouTube stream and selected format |
| `SLS_RTSP_URL` | RTSP address of the IP camera |
| `CAPTURE_INTERVAL` | Time between captures, in seconds |
| `CAMERA_COUNT` | Number of configured cameras |
| `SLS_WORKERS` | Number of communication workers |
| `SERVER_HOST` | Address of the processing server |
| `SERVER_PORT` / `MONITOR_PORT` | Image and monitoring TCP ports |

The example uses three cameras and four workers for an illustrative run, not a universal optimal configuration. Use the source settings and worker count appropriate to your test.

For the Azure AI Vision version, configure the following **on the server**:

```dotenv
AZURE_VISION_ENDPOINT=https://YOUR_RESOURCE.cognitiveservices.azure.com
AZURE_VISION_KEY=YOUR_PRIVATE_API_KEY
SERVER_PORT=5001
MONITOR_PORT=5002
```

Never commit real API keys, private SSH keys, or the `.env` file. Do not expose the experimental TCP server directly to untrusted networks; production deployment requires stronger authentication and encrypted communication.

### 5. Start the system

**On the Azure VM:**

```bash
source .venv/bin/activate
python scripts/server.py
```

The server configures its detection engine, starts the image and monitoring listeners and waits for client connections.

**On the local client:**

```powershell
.\.venv\Scripts\Activate.ps1
python main.py
```

The client loads camera configurations, checks the video sources, establishes connections, starts monitoring and begins image processing.

The VS Code tasks defined in `.vscode/tasks.json` can also be used to launch the server, client, resource analysis and YOLO/Vision comparison.

<<<<<<< HEAD
## Run previous versions
=======
## 8. Run previous versions
>>>>>>> a27f9ab (Added a more organized readme file to the project)

### Local processing — `v.1.0.0`

```bash
git switch --detach v.1.0.0
python -m pip install -r requirements.txt
```

Configure the matching `.env.example`. Run the capture and processing scripts in separate terminals with the virtual environment activated:

```bash
python scripts/capture_frames.py
```

```bash
python scripts/process_frames.py
```

For resource monitoring and visualisation:

```bash
python scripts/monitor_resources.py
python scripts/analyze_resources.py
python scripts/plot_results.py
```

Launch monitoring while the workload is running, then analyse and plot results after the experiment.

### Single-camera cloud processing — `v.1.0.3-updated`

Select the same branch on the VM and client. Configure the client's server address and capture source.

```bash
git switch v.1.0.3-updated
python -m pip install -r requirements.txt
```

Run `python scripts/server.py` on the VM and `python scripts/capture_frames.py` on the client.

### Optimised multi-camera processing — `v.1.0.4-optimized`

Select the branch on both machines, install its dependencies and configure the camera count and communication workers.

```bash
git switch v.1.0.4-optimized
```

Run `python scripts/server.py` on the VM and `python main.py` on the client.

### Controlled load test — `v.1.0.4-benchmark`

Run both the client and server on the **same Azure VM**. Select the benchmark branch, configure its environment and start the server in a separate terminal:

```bash
git switch v.1.0.4-benchmark
python -m pip install -r requirements.txt
python scripts/server.py
```

In another VM terminal, with the virtual environment activated:

```bash
SLS_LOAD_TEST=true \
CAMERA_COUNT=65 \
CAPTURE_INTERVAL=5 \
SLS_WORKERS=4 \
SERVER_HOST=127.0.0.1 \
SLS_TEST_DURATION=300 \
python main.py
```

This test simulates 65 virtual cameras using a repeated sample image from `material/image.png` over 300 seconds. It avoids external camera connections and internet transport between the client and the server.

<<<<<<< HEAD
## Monitoring and results
=======
## 9. Monitoring and results
>>>>>>> a27f9ab (Added a more organized readme file to the project)

SLS records numerical results in CSV files rather than relying only on terminal messages. The local and cloud versions collect metrics appropriate to their architectures.

| File | Purpose |
| --- | --- |
| `results/people_count.csv` | Per-frame person count, timestamps and processing times; later versions include Camera ID and round-trip time |
| `results/resource_usage.csv` | CPU, RAM and network resource measurements |
| `results/camera_availability.csv` | Camera availability and reconnection events |
| `results/resource_summary.csv` | Aggregated performance metrics |
| `results/resource_summary.txt` | Human-readable analysis summary (when generated by the relevant version) |

After running an experiment:

```bash
python scripts/analyze_resources.py
```

The analysis script produces a performance summary. Depending on the selected version, the results may also be visualised using plots or a graphical analysis interface. Archive CSV files from each run under a separate report directory before starting another experiment.

<<<<<<< HEAD
## Performance experiments
=======
## 10. Performance experiments
>>>>>>> a27f9ab (Added a more organized readme file to the project)

### Live multi-camera test — YOLO architecture

The original single communication worker was progressively replaced by a worker pool to reduce communication bottlenecks.

- The initial architecture handled approximately **7 cameras** in the reported live experiments.
- The optimised architecture reached approximately **13 live cameras**, but network and source instability influenced the results.
- At **20 cameras**, queue-full warnings and skipped frames were observed.

These observations are not a guarantee of stable capacity for every network, camera source or hardware configuration.

### Isolated VM benchmark — YOLO architecture

The controlled load test uses a five-second capture interval and runs for five minutes.

| Metric | 65 cameras / 4 workers | 70 cameras / 8 workers |
| --- | ---: | ---: |
| Generated frames | 3,900 | 4,200 |
| Completed frames | 3,900 | 3,915 |
| Frames delivered within 5 s | 3,900 | 592 |
| On-time delivery | **100%** | **14.10%** |
| Queue drops | 0 | 285 |
| Failed requests | 0 | 0 |
| Mean end-to-end latency | 2.217 s | 9.688 s |
| 95th-percentile latency | 3.987 s | 11.943 s |

<<<<<<< HEAD
=======
<p align="center">
  <img src="docs/assets/readme/benchmark.png" alt="65 cameras: 100% on-time, 2.217 s mean latency; 70 cameras: 14.10% on-time, 9.688 s mean latency." width="100%">
</p>

>>>>>>> a27f9ab (Added a more organized readme file to the project)
The experiment also achieved 100% on-time delivery with 65 cameras and eight workers. In that run, average system CPU usage was approximately 50.19% and average system RAM usage was approximately 9.09%.

**Conclusion:** 65 virtual cameras represented the highest tested workload that met the five-second deadline without frame loss. The system began to saturate at 70 cameras even though the VM had unused resources. This demonstrates a limit of the tested architecture and workload, not a universal hardware capacity limit.

<<<<<<< HEAD
## YOLOv8 vs. Azure AI Vision
=======
## 11. YOLOv8 vs. Azure AI Vision
>>>>>>> a27f9ab (Added a more organized readme file to the project)

| Aspect | YOLOv8 on Azure VM | Azure AI Vision |
| --- | --- | --- |
| Inference location | Virtual machine | Managed AI service |
| Processing workload on VM | Model inference + communication | API communication and result parsing |
| Detection result | Person count from model detections | Person detections and image tags from JSON |
| Communication | Client ↔ VM | Client ↔ VM ↔ Vision service |
| Main constraints | VM capacity and model concurrency | API latency, quota and service availability |
| Cost considerations | VM infrastructure | VM infrastructure plus applicable API usage charges |

In the ten-image comparison shown during the project presentation:

| Metric | YOLOv8 | Azure AI Vision |
| --- | ---: | ---: |
| Sum of person detections | 50 | 72 |
| Images compared | 10 | 10 |

Azure AI Vision returned more detections on nine of the ten images. This indicates a difference in detection behaviour, not proof of higher accuracy. Accuracy requires comparison with manually annotated ground truth, including false positives and false negatives. Counts summed across images do not represent unique individuals.

The comparison script can be run from the repository root on the Vision branch:

```bash
python material/ComparaisonVision-Yolo.py
```

The script requires valid Vision credentials and the YOLOv8n model file at `scripts/yolov8n.pt`. Use a separate local test environment if comparing both engines, and keep credentials private.

<<<<<<< HEAD
## Project structure
=======
## 12. Project structure
>>>>>>> a27f9ab (Added a more organized readme file to the project)

Main files in the Azure AI Vision version:

```text
SmartLight-Cloud/
├── .vscode/
│   └── tasks.json
├── material/
│   ├── accuracy/
│   ├── image.png
│   └── ComparaisonVision-Yolo.py
├── reports/
├── results/
├── scripts/
│   ├── config/
│   │   ├── camera_config.py
│   │   ├── camera_registry.py
│   │   └── network_config.py
│   ├── camera_manager.py
│   ├── camera_source.py
│   ├── capture_frames.py
│   ├── client.py
│   ├── server.py
│   ├── process_frames.py
│   ├── monitor_resources.py
│   └── analyze_resources.py
├── .env.example
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

Scripts and outputs differ across historical versions. Use the appropriate tag or branch to reproduce a specific part of the project.

<<<<<<< HEAD
## Limitations and future work
=======
## 13. Limitations and future work
>>>>>>> a27f9ab (Added a more organized readme file to the project)

- Validate detection accuracy against manually annotated images.
- Test additional camera streams, network conditions and capture intervals.
- Evaluate latency, throughput, quotas and actual costs for Azure AI Vision under load.
- Explore further improvements to the processing architecture and backpressure handling.
- Integrate the person-count output into a real lighting controller.
- Introduce secure authentication, encrypted transport and production-grade operational monitoring.
- Use authorised video sources and minimise storage of personal image data.

<<<<<<< HEAD
## Project team

**Faculty of Sciences and Techniques of Settat — Hassan First University**

Academic project in Cloud Computing and Artificial Intelligence.

| Role | Name |
| --- | --- |
| Student | Youssef Fissal |
| Student | Oussama Ait Mendil |
| Supervisor | M. Abdellah Ezzati |

---

**Smart Lighting System — From local computer vision to distributed cloud intelligence.**
=======
---

<div align="center">

**Smart Lighting System — From local computer vision to distributed cloud intelligence.**

[GitHub repository](https://github.com/yousseffissal/SmartLight-Cloud) · [Interactive dashboard](https://smart-lighting-system-seven.vercel.app/)

</div>
>>>>>>> a27f9ab (Added a more organized readme file to the project)
