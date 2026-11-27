import copy
import sys
import io
import contextlib
from io import StringIO
from tabulate import tabulate
import matplotlib.pyplot as plt
import numpy as np

from FCFS import FCFS
from SJF import SJF
from Priority import Priority
from RR import RoundRobin


def count_context_switches(pid_sequence):
    """
    Counts context switches between distinct processes.
    Consecutive executions of the same PID do not count as a switch.
    """
    if not pid_sequence:
        return 0
    condensed = []
    for pid in pid_sequence:
        if not condensed or condensed[-1] != pid:
            condensed.append(pid)
    return max(0, len(condensed) - 1)


def extract_metrics_fcfs(processes):
    """
    Runs FCFS on a deep copy of processes.
    FCFS format after run: [PID, Arrival, Burst, Completion, Turnaround, Waiting]
    """
    data = copy.deepcopy(processes)
    captured_gantt = []

    fcfs = FCFS()
    fcfs.plot_gantt = lambda gantt: captured_gantt.extend(gantt)
    fcfs.printData = lambda *args, **kwargs: None

    fcfs.processData(data)

    n = len(data)
    total_tat = sum(p[4] for p in data)
    total_wt = sum(p[5] for p in data)

    # In FCFS (non-preemptive), Response Time = Start Time - Arrival Time = Waiting Time
    avg_tat = total_tat / n
    avg_wt = total_wt / n
    avg_rt = avg_wt

    # Context switches: each transition from one process to the next
    pid_seq = [g[0] for g in captured_gantt]
    context_switches = count_context_switches(pid_seq)

    return {
        "name": "FCFS",
        "avg_wt": avg_wt,
        "avg_tat": avg_tat,
        "avg_rt": avg_rt,
        "context_switches": context_switches,
        "data": data,
        "gantt": captured_gantt,
    }


def extract_metrics_sjf(processes):
    """
    Runs SJF on a deep copy of processes.
    SJF format after run: [PID, Arrival, Rem_BT, Completed, Original_Burst, CT, TAT, WT]
    """
    data = copy.deepcopy(processes)
    captured_sequence = []
    captured_gantt = []

    orig_print = SJF.printData
    try:
        SJF.printData = lambda self, pdata, tat, wt, seq: captured_sequence.extend(seq)
        sjf = SJF()
        sjf.plot_gantt = lambda gantt: captured_gantt.extend(gantt)
        sjf.processData(data)
    finally:
        SJF.printData = orig_print

    n = len(data)
    total_tat = sum(p[6] for p in data)
    total_wt = sum(p[7] for p in data)

    # Response Time: find first tick when process was selected in sequence_of_process
    total_rt = 0
    for p in processes:
        pid = p[0]
        arrival = p[1]
        try:
            first_alloc_tick = captured_sequence.index(pid)
        except ValueError:
            first_alloc_tick = arrival
        total_rt += max(0, first_alloc_tick - arrival)

    avg_tat = total_tat / n
    avg_wt = total_wt / n
    avg_rt = total_rt / n
    context_switches = count_context_switches(captured_sequence)

    return {
        "name": "SJF (Preemptive)",
        "avg_wt": avg_wt,
        "avg_tat": avg_tat,
        "avg_rt": avg_rt,
        "context_switches": context_switches,
        "data": data,
        "gantt": captured_gantt,
    }


def extract_metrics_priority(processes):
    """
    Runs Priority Scheduling on a deep copy of processes.
    Priority format after run: [PID, Arrival, Rem_BT, Priority, Completed, Original_Burst, CT, TAT, WT]
    """
    data = copy.deepcopy(processes)
    for p in data:
        if len(p) < 4 or p[3] is None:
            if len(p) < 4:
                p.append(0)
            else:
                p[3] = 0

    captured_gantt = []
    captured_sequence = []

    orig_print = Priority.printData
    try:
        Priority.printData = lambda self, pdata, tat, wt, seq: captured_sequence.extend(seq)
        prio = Priority()
        prio.plot_gantt = lambda gantt: captured_gantt.extend(gantt)
        prio.processData(data)
    finally:
        Priority.printData = orig_print

    n = len(data)
    total_tat = sum(p[7] for p in data)
    total_wt = sum(p[8] for p in data)

    # Response Time: find first tick when process was selected in sequence_of_process
    total_rt = 0
    for p in processes:
        pid = p[0]
        arrival = p[1]
        try:
            first_alloc_tick = captured_sequence.index(pid)
        except ValueError:
            first_alloc_tick = arrival
        total_rt += max(0, first_alloc_tick - arrival)

    avg_tat = total_tat / n
    avg_wt = total_wt / n
    avg_rt = total_rt / n
    context_switches = count_context_switches(captured_sequence)

    return {
        "name": "Priority (Preemptive)",
        "avg_wt": avg_wt,
        "avg_tat": avg_tat,
        "avg_rt": avg_rt,
        "context_switches": context_switches,
        "data": data,
        "gantt": captured_gantt,
    }


def extract_metrics_rr(processes, time_quantum):
    """
    Runs Round Robin on a deep copy of processes.
    RR format after run: [PID, Arrival, Rem_BT, Completed, Original_Burst, CT, TAT, WT]
    """
    data = copy.deepcopy(processes)
    captured_gantt = []

    rr = RoundRobin()
    rr.plot_gantt = lambda gantt: captured_gantt.extend(gantt)
    rr.printData = lambda *args, **kwargs: None

    old_stdin = sys.stdin
    sys.stdin = StringIO(f"{time_quantum}\n")
    try:
        rr.processData(data)
    finally:
        sys.stdin = old_stdin

    n = len(data)
    total_tat = sum(p[6] for p in data)
    total_wt = sum(p[7] for p in data)

    first_seen = {}
    for pid, start, end in captured_gantt:
        if pid not in first_seen:
            first_seen[pid] = start

    total_rt = 0
    for p in processes:
        pid = p[0]
        arrival = p[1]
        alloc_time = first_seen.get(pid, arrival)
        total_rt += max(0, alloc_time - arrival)

    avg_tat = total_tat / n
    avg_wt = total_wt / n
    avg_rt = total_rt / n

    pid_seq = [g[0] for g in captured_gantt]
    context_switches = count_context_switches(pid_seq)

    return {
        "name": f"Round Robin (Q={time_quantum})",
        "avg_wt": avg_wt,
        "avg_tat": avg_tat,
        "avg_rt": avg_rt,
        "context_switches": context_switches,
        "data": data,
        "gantt": captured_gantt,
    }


def generate_workload_explanation(processes, results, chosen_obj_key, winners, time_quantum):
    """
    Generates a clear explanation of why the winner performed best
    on this specific set of input processes.
    """
    n = len(processes)
    bursts = [p[2] for p in processes]
    arrivals = [p[1] for p in processes]
    min_bt = min(bursts)
    max_bt = max(bursts)
    bt_spread = max_bt - min_bt
    avg_bt = sum(bursts) / n

    obj_labels = {
        "avg_wt": "Average Waiting Time",
        "avg_tat": "Average Turnaround Time",
        "avg_rt": "Average Response Time",
    }
    target_metric = obj_labels[chosen_obj_key]

    explanation = []
    explanation.append("=" * 82)
    explanation.append("               WORKLOAD-SPECIFIC PERFORMANCE ANALYSIS")
    explanation.append("=" * 82)
    explanation.append(f"Workload Profile ({n} processes entered):")
    explanation.append(f"  • Burst Time Range : {min_bt} to {max_bt} (Spread = {bt_spread}, Mean = {avg_bt:.2f})")
    explanation.append(f"  • Arrival Range    : {min(arrivals)} to {max(arrivals)}")
    explanation.append(f"  • Selected Target  : {target_metric}")
    explanation.append("-" * 82)

    winner_names = [w["name"] for w in winners]
    winning_val = winners[0][chosen_obj_key]

    if len(winners) > 1:
        explanation.append(f"RESULT: TIE between {', '.join(winner_names)} ({winning_val:.2f} time units).")
        explanation.append("Why the tie occurred for this specific input:")
        explanation.append("  • The arrival times and burst characteristics allowed both algorithms to schedule")
        explanation.append("    the critical processes in the exact same sequence or with identical cumulative delays.")
    else:
        winner = winners[0]
        explanation.append(f"RESULT: {winner['name']} performed best with {target_metric} = {winning_val:.2f} time units.")
        explanation.append("Why this algorithm won for THIS specific input:")

        if "SJF" in winner["name"]:
            if bt_spread > 0:
                explanation.append(f"  • High Burst Variation: Shorter jobs (BT near {min_bt}) preempted or executed ahead of")
                explanation.append(f"    longer jobs (BT up to {max_bt}), drastically reducing queue waiting for the majority.")
            else:
                explanation.append("  • With uniform bursts, SJF executed jobs with minimum remaining times efficiently.")
        elif "Round Robin" in winner["name"]:
            explanation.append(f"  • The Time Quantum ({time_quantum}) gave CPU time slices rapidly to all {n} processes.")
            explanation.append("  • This minimized initial response delays, allowing every process to begin without waiting")
            explanation.append("    for a preceding long process to complete.")
        elif "Priority" in winner["name"]:
            explanation.append("  • The user-assigned priorities prioritized urgent tasks immediately upon arrival,")
            explanation.append(f"    optimizing execution order and finishing high-priority jobs with minimal delay.")
        elif "FCFS" in winner["name"]:
            explanation.append("  • Processes arrived in an order that naturally avoided the 'convoy effect'.")
            explanation.append(f"  • FCFS incurred the fewest context switches ({winner['context_switches']}), running with zero preemption overhead.")

    # Show Context Switch trade-offs for this workload
    explanation.append("-" * 82)
    explanation.append("Context Switch Overhead for this workload:")
    for r in results:
        explanation.append(f"  • {r['name']:<25}: {r['context_switches']} context switches")

    # Critical educational reminder
    explanation.append("-" * 82)
    explanation.append("IMPORTANT: This recommendation applies ONLY to this specific workload and target.")
    explanation.append("There is NO single universally best scheduling algorithm:")
    explanation.append("  - SJF minimizes average wait/turnaround time, but risks starvation for long processes.")
    explanation.append("  - Round Robin ensures fairness and responsiveness, but adds context switch overhead.")
    explanation.append("  - Priority scheduling honors process urgency, but low priorities may starve without aging.")
    explanation.append("  - FCFS has zero preemption overhead, but suffers if long jobs arrive first.")
    explanation.append("=" * 82)

    return "\n".join(explanation)


def compare_all(processes, time_quantum=None, objective=None, show_plot=True):
    """
    Executes all four CPU scheduling algorithms on isolated copies of the given
    dataset, analyzes the specific workload, and recommends the best algorithm.
    """
    # Print entered process table
    print("\n" + "=" * 82)
    print("                           ENTERED PROCESS DATASET")
    print("=" * 82)
    proc_headers = ["Process ID", "Arrival Time", "Burst Time", "Priority"]
    proc_table = []
    for p in processes:
        p_row = [p[0], p[1], p[2], p[3] if len(p) >= 4 and p[3] is not None else 0]
        proc_table.append(p_row)
    print(tabulate(proc_table, headers=proc_headers, tablefmt="fancy_grid"))

    # Prompt for Time Quantum if not supplied
    if time_quantum is None:
        try:
            val = input("\nEnter Time Quantum for Round Robin (default 2): ").strip()
            time_quantum = int(val) if val else 2
        except ValueError:
            time_quantum = 2

    # Prompt for Objective if not supplied
    if objective is None:
        print("\nSELECT YOUR OPTIMIZATION OBJECTIVE:")
        print("  1. Minimize Average Waiting Time (AWT)")
        print("  2. Minimize Average Turnaround Time (ATAT)")
        print("  3. Minimize Average Response Time (ART)")
        try:
            obj_choice = int(input("Enter choice (1-3, default 1): ").strip() or "1")
        except ValueError:
            obj_choice = 1
    else:
        obj_choice = objective

    obj_mapping = {
        1: ("avg_wt", "Lowest Average Waiting Time"),
        2: ("avg_tat", "Lowest Average Turnaround Time"),
        3: ("avg_rt", "Lowest Average Response Time"),
    }
    chosen_key, chosen_label = obj_mapping.get(obj_choice, ("avg_wt", "Lowest Average Waiting Time"))

    print(f"\n[Target Objective]: {chosen_label}")
    input("Press Enter to Analyze Processes and Compare Algorithms...")

    print("\n" + "=" * 82)
    print(f"       ANALYZING WORKLOAD ACROSS ALL 4 ALGORITHMS (RR Quantum = {time_quantum})")
    print("=" * 82)

    old_show = plt.show
    plt.show = lambda *args, **kwargs: None

    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            res_fcfs = extract_metrics_fcfs(processes)
            res_sjf = extract_metrics_sjf(processes)
            res_prio = extract_metrics_priority(processes)
            res_rr = extract_metrics_rr(processes, time_quantum)
    finally:
        plt.show = old_show

    results = [res_fcfs, res_sjf, res_prio, res_rr]

    # Find minimum values for each metric
    best_wt = min(r["avg_wt"] for r in results)
    best_tat = min(r["avg_tat"] for r in results)
    best_rt = min(r["avg_rt"] for r in results)
    best_cs = min(r["context_switches"] for r in results)

    table_data = []
    for r in results:
        wt_str = f"{r['avg_wt']:.2f}" + (" [Best]" if r["avg_wt"] == best_wt else "")
        tat_str = f"{r['avg_tat']:.2f}" + (" [Best]" if r["avg_tat"] == best_tat else "")
        rt_str = f"{r['avg_rt']:.2f}" + (" [Best]" if r["avg_rt"] == best_rt else "")
        cs_str = f"{r['context_switches']}" + (" [Lowest]" if r["context_switches"] == best_cs else "")
        table_data.append([r["name"], wt_str, tat_str, rt_str, cs_str])

    headers = [
        "Scheduling Algorithm",
        "Avg Waiting Time",
        "Avg Turnaround Time",
        "Avg Response Time",
        "Context Switches",
    ]

    print("\n" + tabulate(table_data, headers=headers, tablefmt="fancy_grid"))

    # Determine Winners for the Chosen Objective
    best_val_for_obj = min(r[chosen_key] for r in results)
    winners = [r for r in results if r[chosen_key] == best_val_for_obj]

    # Print Workload Analysis and Explanation
    explanation = generate_workload_explanation(processes, results, chosen_key, winners, time_quantum)
    print("\n" + explanation)

    if show_plot:
        plot_comparison_chart(results, chosen_key)

    return results, winners


def plot_comparison_chart(results, highlighted_metric="avg_wt"):
    """
    Renders a side-by-side grouped bar chart comparing Waiting Time,
    Turnaround Time, Response Time, and Context Switches across all four algorithms.
    """
    algorithms = [r["name"] for r in results]
    avg_wt = [r["avg_wt"] for r in results]
    avg_tat = [r["avg_tat"] for r in results]
    avg_rt = [r["avg_rt"] for r in results]
    ctx_switches = [r["context_switches"] for r in results]

    x = np.arange(len(algorithms))
    width = 0.20

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={'width_ratios': [3, 1.2]})

    # Main plot: Time metrics
    r1 = ax1.bar(x - width, avg_wt, width, label="Avg Waiting Time", color="#4C72B0")
    r2 = ax1.bar(x, avg_tat, width, label="Avg Turnaround Time", color="#55A868")
    r3 = ax1.bar(x + width, avg_rt, width, label="Avg Response Time", color="#C44E52")

    ax1.set_ylabel("Time Units", fontsize=11)
    ax1.set_title("CPU Scheduling Performance Comparison", fontsize=13, pad=12)
    ax1.set_xticks(x)
    ax1.set_xticklabels(algorithms, fontsize=9, rotation=10)
    ax1.legend(loc="upper left")
    ax1.grid(axis="y", linestyle="--", alpha=0.7)

    # Subplot: Context switches
    r4 = ax2.bar(x, ctx_switches, width * 1.5, label="Context Switches", color="#8172B3")
    ax2.set_ylabel("Count", fontsize=11)
    ax2.set_title("Total Context Switches", fontsize=13, pad=12)
    ax2.set_xticks(x)
    ax2.set_xticklabels([r["name"].split()[0] for r in results], fontsize=9)
    ax2.grid(axis="y", linestyle="--", alpha=0.7)

    def autolabel(rects, ax, fmt="{:.2f}"):
        for rect in rects:
            height = rect.get_height()
            ax.annotate(
                fmt.format(height),
                xy=(rect.get_x() + rect.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    autolabel(r1, ax1, "{:.2f}")
    autolabel(r2, ax1, "{:.2f}")
    autolabel(r3, ax1, "{:.2f}")
    autolabel(r4, ax2, "{:d}")

    fig.tight_layout()
    plt.show()
