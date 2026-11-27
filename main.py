import sys

# Ensure UTF-8 output on Windows consoles for tabulate box-drawing characters
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
from FCFS import FCFS
from SJF import SJF
from Priority import Priority
from RR import RoundRobin
from comparison import compare_all
import csv
import matplotlib.pyplot as plt

# Helper to load processes from CSV
def load_processes_from_csv(filename):
    processes = []
    with open(filename, newline='') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            # All values as int, Priority is optional
            pid = int(row['PID'])
            arrival = int(row['Arrival'])
            burst = int(row['Burst'])
            priority = int(row['Priority']) if 'Priority' in row and row['Priority'] != '' else None
            if priority is not None:
                processes.append([pid, arrival, burst, priority])
            else:
                processes.append([pid, arrival, burst])
    return processes

def get_manual_input(need_priority=False):
    n = int(input("How many processes? "))
    processes = []
    for i in range(n):
        pid = int(input(f"Enter Process ID for process #{i+1}: "))
        arrival = int(input(f"Enter Arrival Time for Process {pid}: "))
        burst = int(input(f"Enter Burst Time for Process {pid}: "))
        if need_priority:
            priority = int(input(f"Enter Priority for Process {pid}: "))
            processes.append([pid, arrival, burst, priority])
        else:
            processes.append([pid, arrival, burst])
    return processes

def main():
    print("                                    ===== CPU SCHEDULING SIMULATOR =====")
    print("")
    print('-'*125)
    print("WHICH ALGORITHM DO YOU WANT TO RUN?")
    print("")
    print("1. PRESS 1 FOR FCFS ALGORITHM (First Come First Serve)")
    print("2. PRESS 2 FOR SJF ALGORITHM (Shortest Job First)")
    print("3. PRESS 3 FOR Priority ALGORITHM (Priority-based Scheduling)")
    print("4. PRESS 4 FOR Round-Robin ALGORITHM (Time Quantum Scheduling)")
    print("5. PRESS 5 TO COMPARE ALL ALGORITHMS")
    print("")
    choice = int(input("ENTER A NUMBER: "))
    print("")
    if choice not in [1, 2, 3, 4, 5]:
        print("Invalid choice! Please enter a number between 1 and 5.")
        return
    print("How do you want to provide process data?")
    print("1. Manual input")
    print("2. Load from processes.csv")
    mode = int(input("Enter 1 or 2: "))
    if mode == 2:
        filename = "processes.csv"
        processes = load_processes_from_csv(filename)
    else:
        need_priority = (choice in [3, 5])
        processes = get_manual_input(need_priority=need_priority)
    if choice == 1:
        fcfs = FCFS()
        fcfs.processData([p.copy() for p in processes])
        plt.show()
    elif choice == 2:
        sjf = SJF()
        sjf.processData([p.copy() for p in processes])
        plt.show()
    elif choice == 3:
        priority = Priority()
        priority.processData([p.copy() for p in processes])
        plt.show()
    elif choice == 4:
        rr = RoundRobin()
        rr.processData([p.copy() for p in processes])
        plt.show()
    elif choice == 5:
        compare_all(processes)

if __name__ == "__main__":
    main()