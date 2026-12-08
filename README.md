# 🖥️ CPU Scheduling Simulator

A Python-based CPU scheduling simulator that implements, visualizes, and compares four classic operating system scheduling algorithms. Features both a **command-line interface** and a **modern desktop GUI** built with Tkinter.

---

## ✨ Key Features

- **Four Scheduling Algorithms** — FCFS, SJF (Preemptive), Priority (Preemptive), Round Robin
- **Interactive GUI** — Full-featured desktop application with process entry, Gantt chart visualization, and side-by-side algorithm comparison
- **CLI Mode** — Lightweight terminal interface for quick simulations
- **Gantt Chart Visualization** — Color-coded timeline charts for every algorithm
- **Algorithm Comparison** — Run all four algorithms on the same dataset, compare metrics, and identify the optimal choice
- **Workload Analysis** — Automated explanation of why a particular algorithm performed best
- **Flexible Input** — Manual process entry or CSV file import
- **Performance Metrics** — Average Waiting Time, Turnaround Time, Response Time, and Context Switches

---

## 📋 Algorithms Implemented

| Algorithm | Type | Description |
|-----------|------|-------------|
| **FCFS** | Non-preemptive | Processes execute in arrival order |
| **SJF** | Preemptive | Shortest remaining burst time runs first |
| **Priority** | Preemptive | Highest priority process runs first |
| **Round Robin** | Preemptive | Fixed time quantum with circular ready queue |

---

## 🛠️ Technologies Used

- **Python 3.6+**
- **Tkinter / ttk** — Desktop GUI framework
- **Matplotlib** — Gantt chart and comparison bar chart rendering
- **NumPy** — Numerical computations for chart rendering
- **Tabulate** — Formatted console table output
- **CSV** — Dataset import/export

---

## 🚀 Installation

1. **Clone the repository:**
   ```cmd
   git clone https://github.com/Mustaqeem29/cpu-scheduling-simulator.git
   cd cpu-scheduling-simulator
   ```

2. **Create and activate a virtual environment (recommended):**

   **Windows (CMD):**
   ```cmd
   python -m venv .venv
   .venv\Scripts\activate.bat
   ```

   **Windows (PowerShell):**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   **macOS / Linux:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```cmd
   pip install -r requirements.txt
   ```

---

## ▶️ How to Run

### GUI Mode (Recommended)
```bash
python gui.py
```
Opens a desktop window where you can:
- Add processes manually or load from CSV
- Select an algorithm (FCFS, SJF, Priority, Round Robin, or Compare All)
- Set time quantum for Round Robin
- Choose an optimization objective for comparison
- View results, Gantt charts, and comparison dashboards

### CLI Mode
```bash
python main.py
```
Follow the interactive prompts to select an algorithm and provide process data.

### Run Tests
```bash
python test.py
```
Runs all four algorithms on the sample dataset in `test.csv`.

---

## 📂 Project Structure

```
cpu-scheduling-simulator/
├── main.py            # CLI entry point
├── gui.py             # Desktop GUI application (Tkinter)
├── FCFS.py            # First-Come, First-Served algorithm
├── SJF.py             # Shortest Job First (Preemptive) algorithm
├── Priority.py        # Priority Scheduling (Preemptive) algorithm
├── RR.py              # Round Robin algorithm
├── comparison.py      # Cross-algorithm comparison engine & metrics
├── test.py            # Automated test runner
├── processes.csv      # Sample dataset for simulation
├── test.csv           # Sample dataset for testing
├── requirements.txt   # Python dependencies
├── .gitignore         # Git ignore rules
└── README.md          # Project documentation
```

---

## 📊 Example

### Sample Input (`processes.csv`)
```csv
PID,Arrival,Burst,Priority
1,0,5,2
2,2,3,1
3,4,1,3
```

### Sample CLI Output
```
===== CPU SCHEDULING SIMULATOR =====

WHICH ALGORITHM DO YOU WANT TO RUN?

1. PRESS 1 FOR FCFS ALGORITHM (First Come First Serve)
2. PRESS 2 FOR SJF ALGORITHM (Shortest Job First)
3. PRESS 3 FOR Priority ALGORITHM (Priority-based Scheduling)
4. PRESS 4 FOR Round-Robin ALGORITHM (Time Quantum Scheduling)
5. PRESS 5 TO COMPARE ALL ALGORITHMS

FCFS Scheduling Results:
╒══════════════╤═══════════╤═════════╤══════════════╤══════════════╤═══════════╕
│   Process ID │   Arrival │   Burst │   Completion │   Turnaround │   Waiting │
╞══════════════╪═══════════╪═════════╪══════════════╪══════════════╪═══════════╡
│            1 │         0 │       5 │            5 │            5 │         0 │
├──────────────┼───────────┼─────────┼──────────────┼──────────────┼───────────┤
│            2 │         2 │       3 │            8 │            6 │         3 │
├──────────────┼───────────┼─────────┼──────────────┼──────────────┼───────────┤
│            3 │         4 │       1 │            9 │            5 │         4 │
╘══════════════╧═══════════╧═════════╧══════════════╧══════════════╧═══════════╛

Average Turnaround Time: 5.33
Average Waiting Time:    2.33
```

### Sample GUI Output
![CPU Scheduling Simulator GUI](assets/gui_screenshot.png)

---

## 🔮 Future Improvements

- [ ] Add non-preemptive variants of SJF and Priority
- [ ] Implement Multilevel Queue Scheduling
- [ ] Add aging mechanism to prevent starvation
- [ ] Export results to PDF or CSV
- [ ] Add process arrival animation in Gantt chart
- [ ] Web-based interface using Flask or Streamlit
- [ ] Unit test coverage with pytest

---

## 📄 License

This project is for educational purposes as part of an Operating Systems course.
