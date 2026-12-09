# Empirical Evaluation of Covered Compound Indexing in MongoDB vs. Relational MySQL

[!\[Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[!\[Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://www.docker.com/)
[!\[MongoDB 7.0](https://img.shields.io/badge/MongoDB-7.0-47A248.svg)](https://www.mongodb.com/)
[!\[MySQL 8.0](https://img.shields.io/badge/MySQL-8.0-4479A1.svg)](https://www.mysql.com/)

## Overview

This repository contains the complete, reproducible benchmarking suite for **SEG2102 Database Management Systems (September 2026 Session)**. It evaluates query latency (`mean` and `p95`), operational throughput (`ops/sec`), and index storage overhead (`MB`) across four configurations:

1. **`MySQL\_Baseline`**: MySQL 8.0 (InnoDB) with a single-field secondary B+tree index.
2. **`Mongo\_Default\_Baseline`**: MongoDB 7.0 (WiredTiger) with a static single-field index and full document fetches.
3. **`Ablation\_Compound\_Only`**: MongoDB 7.0 with a composite index `(product\_category, amount)` without field projection.
4. **`Proposed\_Covered\_Compound`**: MongoDB 7.0 pairing a composite index `(product\_category, amount)` with strict projection (`{"\_id": 0, "product\_category": 1, "amount": 1}`) to serve queries directly from RAM.

\---

## Repository Structure

```text
dbms-benchmark/
├── docker-compose.yml              # Spawns isolated MySQL 8.0 \& MongoDB 7.0 (2 vCPU, 2GB RAM each)
├── requirements.txt                # Exact Python package dependencies
├── config.py                       # Database credentials, scales (10k–50k), and thread tiers (1–20)
├── setup\_dbs.py                    # Schema \& index initializer
├── benchmark.py                    # Multi-threaded benchmark \& ablation engine (seed=42, 3 runs)
├── plot\_results.py                 # Generates publication-grade matplotlib/seaborn plots
├── results/
│   ├── raw\_benchmark\_results.csv   # Exact numerical outputs reported in Section V of the IEEE paper
│   ├── p95\_latency\_comparison.png  # Fig. 1: p95 tail latency across concurrency levels
│   └── throughput\_ablation.png     # Fig. 2: Throughput comparison with error bars
├── evidence/                       # Mandatory screenshots of actual code execution \& outputs
│   ├── 01\_docker\_containers.png    # Proof of running MySQL \& MongoDB containers
│   ├── 02\_benchmark\_terminal.png   # Terminal output showing scale runs, index sizes \& completion
│   ├── 03\_csv\_raw\_output.png       # Screenshot of generated raw\_benchmark\_results.csv
│   └── 04\_generated\_charts.png     # Visual verification of plotted figures
└── README.md                       # Setup, execution, and verification instructions
```

\---

## Prerequisites \& Environment Specifications

* **Host OS:** Windows 11 Pro 64-bit / Linux / macOS
* **Docker Desktop:** Engine running with WSL 2 backend enabled
* **Python:** Version 3.11 or higher
* **Container Resource Parity:** Both database containers are pinned to **2.0 vCPUs** and **2,048 MB RAM**.

\---

## Step-by-Step Execution Instructions

### 1\. Clone the Repository \& Install Dependencies

```bash
git clone https://github.com/<your-username>/dbms-benchmark.git
cd dbms-benchmark
pip install -r requirements.txt
```

### 2\. Launch Isolated Database Containers

Start MySQL 8.0 and MongoDB 7.0 with pinned hardware limits:

```bash
docker compose up -d
```

Verify both containers are active (`Up` status):

```bash
docker ps
```

### 3\. Execute the Benchmark \& Ablation Suite

Run the deterministic benchmarking script (`RANDOM\_SEED = 42`, 10% warm-up pass, 3 independent trials per configuration):

```bash
python benchmark.py
```

**Expected Terminal Output:**

* Prints scale progress (`10000`, `25000`, `50000` records).
* Logs exact `Index Overhead -> Default Mongo: X.XXX MB | Proposed Compound Mongo: X.XXX MB`.
* Iterates through `1`, `5`, `10`, and `20` worker threads and exports `results/raw\_benchmark\_results.csv`.

### 4\. Generate Performance Charts

Render the figures included in Section V of the final IEEE report:

```bash
python plot\_results.py
```

**Expected Output:**

* Saves `results/p95\_latency\_comparison.png` and `results/throughput\_ablation.png` at 300 DPI.

\---

## Execution Proof \& Reproducibility Verification (`/evidence`)

To guarantee full authenticity and consistency between our codebase and the final IEEE report, the `/evidence` folder contains timestamped screenshots captured directly during our testbed execution:

1. **`evidence/01\_docker\_containers.png`**: Output of `docker ps` and `docker stats` confirming `mysql\_bench` and `mongo\_bench` running simultaneously within their 2GB RAM caps.
2. **`evidence/02\_benchmark\_terminal.png`**: Full console log of `python benchmark.py` executing all dataset scales, index size checks (`collStats`), and concurrency tiers without errors.
3. **`evidence/03\_csv\_raw\_output.png`**: Inspection of `results/raw\_benchmark\_results.csv` matching the exact numerical values reported in **Table II** and **Table III** of the paper.
4. **`evidence/04\_generated\_charts.png`**: Output of `python plot\_results.py` verifying the generated figures match **Fig. 1** and **Fig. 2** in the manuscript.

> \*\*Note for Verification:\*\* Before pushing your final commit to GitHub, capture these four screenshots on your machine, save them inside the `evidence/` directory using the filenames above, and verify that every number in `results/raw\_benchmark\_results.csv` matches the tables written by Member 3 in the final Word document.

