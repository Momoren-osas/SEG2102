# Empirical Evaluation of Covered Compound Indexing in MongoDB vs. Relational MySQL

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://www.docker.com/)
[![MongoDB 7.0](https://img.shields.io/badge/MongoDB-7.0-47A248.svg)](https://www.mongodb.com/)
[![MySQL 8.0](https://img.shields.io/badge/MySQL-8.0-4479A1.svg)](https://www.mysql.com/)

## Overview
This repository contains the reproducible benchmarking suite for **SEG2102 Database Management Systems (September 2026 Session)**. It evaluates query latency (`mean` and `p95`), operational throughput (`ops/sec`), and MongoDB index storage overhead (`MB`) across four configurations:
1. **`MySQL_Baseline`**: MySQL 8.0 (InnoDB) with a single-field secondary B+tree index (`product_category`).
2. **`Mongo_Default_Baseline`**: MongoDB 7.0 (WiredTiger) with a single-field index (`product_category`) and full document fetches.
3. **`Ablation_Compound_Only`**: MongoDB 7.0 with a compound index `(product_category, amount)` without field projection.
4. **`Proposed_Covered_Compound`**: MongoDB 7.0 pairing a compound index `(product_category, amount)` with strict projection (`{"_id": 0, "product_category": 1, "amount": 1}`) to satisfy queries from the index without document disk lookups.

---

## Repository Structure

```text
DBMS-Benchmark/
├── docker-compose.yml              # Spawns isolated MySQL 8.0 & MongoDB 7.0 (2 vCPU, 2048 MB RAM each)
├── requirements.txt                # Python package dependencies
├── config.py                       # Database config, scales (10k–50k), and thread tiers (1–20)
├── setup_dbs.py                    # Standalone schema & baseline index initializer
├── benchmark.py                    # Multi-threaded benchmark & ablation engine (seed=42, 3 runs)
├── plot_results.py                 # Generates 300 DPI matplotlib/seaborn figures
├── verify_repo.py                  # Validates CSV outputs, plots, and (when Docker is up) live DB/explain plans
├── results/
│   ├── raw_benchmark_results.csv   # Numerical outputs reported in Section V of the IEEE paper
│   ├── p95_latency_comparison.png  # Fig. 1: p95 tail latency across concurrency levels (N = 50,000)
│   └── throughput_ablation.png     # Fig. 2: Throughput comparison at 20 threads (N = 50,000)
├── evidence/                       # Execution verification screenshots
│   ├── 01_docker_containers.png    # Output of docker ps / docker stats
│   ├── 02_benchmark_terminal.png   # Terminal log of benchmark.py
│   ├── 03_csv_raw_output.png       # Inspection of results/raw_benchmark_results.csv
│   └── 04_generated_charts.png     # Output of plot_results.py
└── README.md                       # Setup, execution, and verification instructions
```

---

## Prerequisites & Environment Specifications
* **Host OS:** Windows 11 Pro 64-bit / Linux / macOS
* **Docker Desktop:** Engine running (WSL 2 backend on Windows)
* **Python:** Version 3.11 or higher
* **Container Resource Parity:** Both database containers are pinned to **2.0 vCPUs** and **2,048 MB RAM**.

> **Security Note:** The credentials in `config.py` and `docker-compose.yml` (`benchpassword`) are strictly for the local ephemeral Docker test containers and must not be reused in production.

---

## Step-by-Step Execution Instructions

### 1. Clone the Repository & Install Dependencies
```bash
git clone https://github.com/Momoren-osas/SEG2102.git
cd SEG2102/DBMS-Benchmark
pip install -r requirements.txt
```
*(If `DBMS-Benchmark` is pushed as the repository root, run `cd SEG2102` instead.)*

### 2. Launch Isolated Database Containers
Start MySQL 8.0 and MongoDB 7.0 with pinned hardware limits:
```bash
docker compose up -d
```
Verify both containers are active (`Up` status):
```bash
docker ps
```

### 3. Execute the Benchmark & Ablation Suite
Run the deterministic benchmarking script (`RANDOM_SEED = 42`, 10% warm-up pass, 3 independent trials per configuration):
```bash
python benchmark.py
```
**Expected Terminal Output:**
* Prints scale progress (`10000`, `25000`, `50000` records).
* Logs `Index Overhead -> Default Mongo: X.XXX MB | Proposed Compound Mongo: X.XXX MB`.
* Iterates through `1`, `5`, `10`, and `20` worker threads and exports `results/raw_benchmark_results.csv`.

### 4. Generate Performance Charts
Render the figures included in Section V of the IEEE report:
```bash
python plot_results.py
```
**Expected Output:**
* Saves `results/p95_latency_comparison.png` and `results/throughput_ablation.png` at 300 DPI.

### 5. Verify Outputs & Query Execution Plans
Validate the generated CSV, PNG plots, and (while Docker containers are running) live DB connectivity and covered index `explain()` plan:
```bash
python verify_repo.py --live
```
*(Run `python verify_repo.py` without `--live` to validate static files, CSV schema, and plots offline.)*

---

## Execution Proof & Reproducibility Verification (`/evidence`)
Capture and archive the following screenshots during live execution before final submission:
1. `evidence/01_docker_containers.png`: Output of `docker ps` and `docker stats --no-stream` confirming `mysql_bench` and `mongo_bench` running within their 2 GB RAM caps.
2. `evidence/02_benchmark_terminal.png`: Full console log of `python benchmark.py` across all dataset scales and concurrency tiers.
3. `evidence/03_csv_raw_output.png`: View of `results/raw_benchmark_results.csv` matching **Table II** and **Table III** in the paper.
4. `evidence/04_generated_charts.png`: Output of `python plot_results.py` matching **Fig. 1** and **Fig. 2**.
