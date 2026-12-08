"""
CPU Scheduling Simulator - Graphical User Interface (GUI)
=========================================================
Desktop application built with Tkinter (ttk) and embedded Matplotlib.
Compares FCFS, SJF (Preemptive), Priority (Preemptive), and Round Robin.
"""
import os, sys, csv, copy, contextlib
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

from SJF import SJF
from comparison import count_context_switches, extract_metrics_fcfs, extract_metrics_priority, extract_metrics_rr, generate_workload_explanation

PROCESS_COLORS = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4", "#ec4899", "#84cc16", "#6366f1", "#f97316"]
BG_COLOR, CARD_BG, BORDER_COLOR, IDLE_BG = "#f4f6f5", "#ffffff", "#cbd5d1", "#e5e7eb"
DARK_GREEN, PRIMARY_GREEN, PRIMARY_HOVER, PRIMARY_PRESS = "#0f3d26", "#16803c", "#126630", "#0d4d24"
TEXT_DARK, TEXT_MUTED, ROW_ALT_BG = "#111827", "#6b7280", "#f3f7f4"

# --- LOGIC & ALGORITHM RUNNERS ---

# Merges contiguous Gantt chart segments for the same PID
def merge_gantt(gantt):
    m = []
    for pid, s, e in gantt:
        if m and m[-1][0] == pid and m[-1][2] == s: m[-1] = (pid, m[-1][1], e)
        else: m.append((pid, s, e))
    return m

# Rebuilds accurate SJF Gantt chart from execution sequence and arrivals
def build_sjf_gantt(processes, seq):
    arr, cur, ticks = {p[0]: p[1] for p in processes}, 0, []
    for pid in seq:
        cur = max(cur, arr.get(pid, 0))
        ticks.append((pid, cur, cur + 1))
        cur += 1
    return merge_gantt(ticks)

# Runs SJF, captures execution sequence, and rebuilds correct preemption Gantt
def run_sjf(processes):
    data, seq, orig = copy.deepcopy(processes), [], SJF.printData
    try:
        SJF.printData = lambda self, d, t, w, s: seq.extend(s)
        sjf = SJF()
        sjf.plot_gantt = lambda g: None
        with open(os.devnull, "w") as null, contextlib.redirect_stdout(null):
            sjf.processData(data)
    finally:
        SJF.printData = orig
    n = len(data)
    total_rt = sum(max(0, (seq.index(p[0]) if p[0] in seq else p[1]) - p[1]) for p in processes)
    return {
        "name": "SJF (Preemptive)", "avg_wt": sum(p[7] for p in data) / n,
        "avg_tat": sum(p[6] for p in data) / n, "avg_rt": total_rt / n,
        "context_switches": count_context_switches(seq), "data": data,
        "gantt": build_sjf_gantt(processes, seq),
    }

# Executes the requested scheduling algorithm
def run_algorithm(algo, processes, q=2):
    if algo == "FCFS": return extract_metrics_fcfs(processes)
    if algo == "SJF (Preemptive)": return run_sjf(processes)
    if algo == "Priority (Preemptive)":
        res = extract_metrics_priority(processes)
        res["gantt"] = merge_gantt(res["gantt"])
        return res
    if algo == "Round Robin": return extract_metrics_rr(processes, q)
    raise ValueError(f"Unknown algorithm: {algo}")

# Runs all algorithms, finds winners for target objective, and returns explanation
def run_compare_all(processes, q=2, obj_name="Average Waiting Time"):
    key = {"Average Waiting Time": "avg_wt", "Average Turnaround Time": "avg_tat", "Average Response Time": "avg_rt"}.get(obj_name, "avg_wt")
    results = [run_algorithm(a, processes, q) for a in ["FCFS", "SJF (Preemptive)", "Priority (Preemptive)", "Round Robin"]]
    best = min(r[key] for r in results)
    winners = [r for r in results if abs(r[key] - best) < 1e-9]
    return results, winners, generate_workload_explanation(processes, results, key, winners, q), key

# Normalizes diverse post-run row formats into a unified list sorted by PID
def normalize_result_rows(algo, data, procs):
    prio_map = {p[0]: (p[3] if len(p) >= 4 and p[3] is not None else 0) for p in procs}
    rows = []
    for r in data:
        if "FCFS" in algo: row = [r[0], r[1], r[2], prio_map.get(r[0], "-"), r[3], r[4], r[5]]
        elif "Priority" in algo: row = [r[0], r[1], r[5], r[3], r[6], r[7], r[8]]
        else: row = [r[0], r[1], r[4], prio_map.get(r[0], "-"), r[5], r[6], r[7]]
        rows.append(row)
    return sorted(rows, key=lambda x: x[0])

# Validates manual process input fields
def validate_entry(pid_s, arr_s, burst_s, prio_s, existing_pids):
    try:
        pid, arr, burst = int(pid_s.strip()), int(arr_s.strip()), int(burst_s.strip())
        prio = int(prio_s.strip()) if prio_s and prio_s.strip() else 0
    except ValueError: return False, "PID, Arrival, and Burst must be valid integers."
    if pid in existing_pids: return False, f"Process ID {pid} already exists."
    if min(pid, arr, burst, prio) < 0: return False, "Values cannot be negative."
    if burst == 0: return False, "Burst Time must be greater than 0."
    return True, [pid, arr, burst, prio]

# Validates run parameters before starting simulation
def validate_run(processes, algo, q_s):
    if not processes: return False, "Process list cannot be empty. Add processes or load CSV."
    if algo in ("Round Robin", "Compare All"):
        try:
            q = int(q_s.strip())
            return (True, q) if q >= 1 else (False, "Time Quantum must be >= 1.")
        except ValueError: return False, "Time Quantum must be a valid integer."
    return True, 2

# Parses and validates process dataset from CSV file
def load_csv(path):
    procs, pids = [], set()
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m = {k.strip().lower(): v.strip() for k, v in r.items() if k}
            pid, arr, burst = int(m["pid"]), int(m["arrival"]), int(m["burst"])
            prio = int(m["priority"]) if m.get("priority") else 0
            if pid in pids or min(pid, arr, prio) < 0 or burst <= 0: raise ValueError("Invalid values in CSV.")
            pids.add(pid); procs.append([pid, arr, burst, prio])
    if not procs: raise ValueError("Selected CSV is empty.")
    return procs

load_processes_from_csv_file = load_csv
validate_process_input = lambda pid, arr, b, p, pids, req=False: validate_entry(pid, arr, b, p, pids)
validate_run_parameters = validate_run

# --- REUSABLE UI HELPERS ---

# Creates a Treeview table with headings and vertical scrollbar
def make_tree(parent, cols, widths, scroll=True):
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=[c[0] for c in cols], show="headings")
    for col_id, title in cols:
        tree.heading(col_id, text=title)
        tree.column(col_id, width=widths.get(col_id, 80), anchor="center")
    if scroll:
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set); sb.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True)
    return frame, tree

# Creates a summary metric card
def make_card(parent, title, color):
    card = tk.Frame(parent, bg=CARD_BG, relief="solid", bd=1, highlightbackground=BORDER_COLOR)
    tk.Label(card, text=title, font=("Segoe UI", 8, "bold"), fg="#64748b", bg=CARD_BG).pack(anchor="w", padx=10, pady=(8, 2))
    val = tk.Label(card, text="—", font=("Segoe UI", 18, "bold"), fg=color, bg=CARD_BG)
    val.pack(anchor="w", padx=10)
    tk.Label(card, text="time units", font=("Segoe UI", 8), fg="#94a3b8", bg=CARD_BG).pack(anchor="w", padx=10, pady=(0, 8))
    card.val = val
    return card

# --- MAIN APPLICATION FRAME ---

class SchedulerApp(ttk.Frame):
    """Main desktop application window for CPU scheduling simulation."""

    def __init__(self, master=None):
        if master is None: master = tk.Tk()
        super().__init__(master)
        self.master, self.processes, self.chart_canvas = master, [], None
        self.setup_window()
        self.setup_styles()
        self.build_ui()
        self.on_algo_change()
        self.status.config(text="Ready")

    # Configures window title, size, and background
    def setup_window(self):
        top = self.master.winfo_toplevel() if (self.master and hasattr(self.master, "winfo_toplevel")) else self.master
        if top:
            if hasattr(top, "title"): top.title("CPU Scheduling Simulator")
            if hasattr(top, "geometry"): top.geometry("1120x720")
            if hasattr(top, "minsize"): top.minsize(980, 640)
            try: top.configure(background=BG_COLOR)
            except (tk.TclError, AttributeError): pass

    # Sets up modern dark-green & white ttk theme and component styles
    def setup_styles(self):
        self.style = ttk.Style()
        try: self.style.theme_use("clam")
        except tk.TclError: pass
        self.style.configure(".", background=BG_COLOR, foreground=TEXT_DARK, font=("Segoe UI", 9))
        self.style.configure("TFrame", background=BG_COLOR)
        self.style.configure("TLabelframe", background=CARD_BG, bordercolor=DARK_GREEN, borderwidth=1)
        self.style.configure("TLabelframe.Label", background=DARK_GREEN, foreground="#ffffff", font=("Segoe UI", 9, "bold"), padding=(8, 3))
        self.style.configure("TButton", font=("Segoe UI", 9), background="#e5e7eb", foreground=TEXT_DARK, bordercolor=BORDER_COLOR, padding=(8, 4))
        self.style.map("TButton", background=[("active", "#d1d5db"), ("pressed", "#cbd5e1")])
        self.style.configure("Accent.TButton", font=("Segoe UI", 9, "bold"), background=PRIMARY_GREEN, foreground="#ffffff", bordercolor=DARK_GREEN, padding=(10, 5))
        self.style.map("Accent.TButton", background=[("active", PRIMARY_HOVER), ("pressed", PRIMARY_PRESS)], foreground=[("active", "#ffffff")])
        self.style.configure("TEntry", fieldbackground="#ffffff", foreground=TEXT_DARK, bordercolor=BORDER_COLOR, insertcolor=TEXT_DARK)
        self.style.configure("TCombobox", fieldbackground="#ffffff", background="#e5e7eb", foreground=TEXT_DARK, bordercolor=BORDER_COLOR)
        self.style.map("TCombobox", fieldbackground=[("readonly", "#ffffff"), ("disabled", "#f3f4f6")], foreground=[("disabled", TEXT_MUTED)])
        self.style.configure("Treeview", font=("Segoe UI", 9), rowheight=25, background="#ffffff", fieldbackground="#ffffff", foreground=TEXT_DARK, bordercolor=BORDER_COLOR)
        self.style.map("Treeview", background=[("selected", PRIMARY_GREEN)], foreground=[("selected", "#ffffff")])
        self.style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#e8ecea", foreground=TEXT_DARK, bordercolor=BORDER_COLOR)
        self.style.map("Treeview.Heading", background=[("active", "#d8e0dc")])
        self.style.configure("TNotebook", background=BG_COLOR, bordercolor=BORDER_COLOR)
        self.style.configure("TNotebook.Tab", font=("Segoe UI", 9, "bold"), padding=[14, 6], background="#e5e7eb", foreground=TEXT_DARK)
        self.style.map("TNotebook.Tab", background=[("selected", PRIMARY_GREEN), ("active", "#d1d5db")], foreground=[("selected", "#ffffff"), ("active", TEXT_DARK)])

    # Constructs main two-panel layout
    def build_ui(self):
        self.pack(fill="both", expand=True)
        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=8, pady=(8, 0))

        left = ttk.Frame(paned, width=380); paned.add(left, weight=1)
        right = ttk.Frame(paned, width=720); paned.add(right, weight=3)
        self.build_left(left); self.build_right(right)
        self.status = ttk.Label(self, text="Ready", relief="sunken", anchor="w", padding=(10, 4))
        self.status.pack(side="bottom", fill="x")
        self.status_bar = self.status

    # Builds left input panel controls and process list
    def build_left(self, parent):
        form = ttk.LabelFrame(parent, text=" Process Entry ", padding=8)
        form.pack(fill="x", padx=4, pady=4)

        self.pid_ent, self.arr_ent = ttk.Entry(form, width=7), ttk.Entry(form, width=7)
        self.burst_ent, self.prio_ent = ttk.Entry(form, width=7), ttk.Entry(form, width=7)
        self.pid_entry, self.arrival_entry, self.burst_entry, self.priority_entry = self.pid_ent, self.arr_ent, self.burst_ent, self.prio_ent
        self.prio_lbl = ttk.Label(form, text="Priority:")

        for r, (l1, e1, l2, e2) in enumerate([("PID:", self.pid_ent, "Arrival:", self.arr_ent), ("Burst:", self.burst_ent, self.prio_lbl, self.prio_ent)]):
            ttk.Label(form, text=l1).grid(row=r, column=0, padx=3, pady=3, sticky="w"); e1.grid(row=r, column=1, padx=3, pady=3)
            (l2 if isinstance(l2, ttk.Widget) else ttk.Label(form, text=l2)).grid(row=r, column=2, padx=3, pady=3, sticky="w"); e2.grid(row=r, column=3, padx=3, pady=3)

        btn_bar = ttk.Frame(form)
        btn_bar.grid(row=2, column=0, columnspan=4, pady=(6, 2), sticky="ew")
        for txt, cmd in [("Add Process", self.on_add), ("Delete Selected", self.on_del), ("Clear All", self.on_clear)]:
            btn_style = "Accent.TButton" if txt == "Add Process" else "TButton"
            ttk.Button(btn_bar, text=txt, style=btn_style, command=cmd).pack(side="left", expand=True, fill="x", padx=1)

        t_frame = ttk.LabelFrame(parent, text=" Current Processes ", padding=6)
        t_frame.pack(fill="both", expand=True, padx=4, pady=4)
        cols = [("PID", "PID"), ("Arrival", "Arrival"), ("Burst", "Burst"), ("Priority", "Priority")]
        t_box, self.proc_tree = make_tree(t_frame, cols, {"PID": 55, "Arrival": 65, "Burst": 65, "Priority": 65})
        self.proc_tree.tag_configure("even", background="#ffffff")
        self.proc_tree.tag_configure("odd", background=ROW_ALT_BG)
        t_box.pack(fill="both", expand=True)
        self.proc_tree.bind("<<TreeviewSelect>>", self.on_select)
        ttk.Button(t_frame, text="📁 Load CSV Dataset...", command=self.on_load_csv).pack(fill="x", pady=(5, 0))

        opts = ttk.LabelFrame(parent, text=" Simulation Options ", padding=8)
        opts.pack(fill="x", padx=4, pady=4)
        self.algo_var = tk.StringVar(value="FCFS")
        self.algo_cb = ttk.Combobox(opts, textvariable=self.algo_var, state="readonly", values=["FCFS", "SJF (Preemptive)", "Priority (Preemptive)", "Round Robin", "Compare All"])
        self.algo_cb.grid(row=0, column=1, sticky="ew", pady=3)
        self.algo_cb.bind("<<ComboboxSelected>>", lambda e: self.on_algo_change())
        ttk.Label(opts, text="Algorithm:").grid(row=0, column=0, sticky="w", pady=3)

        self.q_lbl = ttk.Label(opts, text="Time Quantum:")
        self.q_lbl.grid(row=1, column=0, sticky="w", pady=3)
        self.quantum_var = tk.StringVar(value="2")
        self.q_ent = ttk.Entry(opts, textvariable=self.quantum_var, width=8)
        self.q_ent.grid(row=1, column=1, sticky="w", pady=3)

        self.obj_lbl = ttk.Label(opts, text="Target Objective:")
        self.obj_lbl.grid(row=2, column=0, sticky="w", pady=3)
        self.obj_var = tk.StringVar(value="Average Waiting Time")
        self.obj_cb = ttk.Combobox(opts, textvariable=self.obj_var, state="readonly", values=["Average Waiting Time", "Average Turnaround Time", "Average Response Time"])
        self.obj_cb.grid(row=2, column=1, sticky="ew", pady=3)
        opts.columnconfigure(1, weight=1)

        act = ttk.Frame(parent)
        act.pack(fill="x", padx=4, pady=(6, 8))
        ttk.Button(act, text="▶  Run Simulation", style="Accent.TButton", command=self.on_run).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(act, text="↺  Reset", command=self.on_reset).pack(side="right")

    # Builds notebook with Results, Gantt Chart, and Comparison tabs
    def build_right(self, parent):
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill="both", expand=True, padx=4, pady=4)
        self.tab_results, self.tab_gantt, self.tab_comp = ttk.Frame(self.notebook, padding=8), ttk.Frame(self.notebook, padding=8), ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.tab_results, text=" Results ")
        self.notebook.add(self.tab_gantt, text=" Gantt Chart ")
        self.notebook.add(self.tab_comp, text=" Comparison ")

        # Results Tab
        cards = ttk.Frame(self.tab_results); cards.pack(fill="x", pady=(0, 8))
        self.card_wt = make_card(cards, "AVERAGE WAITING TIME", PRIMARY_GREEN)
        self.card_tat = make_card(cards, "AVERAGE TURNAROUND TIME", DARK_GREEN)
        self.card_rt = make_card(cards, "AVERAGE RESPONSE TIME", "#15803d")
        for c in (self.card_wt, self.card_tat, self.card_rt): c.pack(side="left", fill="both", expand=True, padx=2)

        res_box = ttk.LabelFrame(self.tab_results, text=" Execution Results ", padding=6); res_box.pack(fill="both", expand=True)
        r_cols = [("PID", "PID"), ("Arrival", "Arrival"), ("Burst", "Burst"), ("Priority", "Priority"), ("Completion", "Completion"), ("Turnaround", "Turnaround"), ("Waiting", "Waiting")]
        r_tree_frame, self.res_tree = make_tree(res_box, r_cols, {"PID": 70, "Arrival": 85, "Burst": 85, "Priority": 70, "Completion": 110, "Turnaround": 110, "Waiting": 95})
        self.res_tree.tag_configure("even", background="#ffffff")
        self.res_tree.tag_configure("odd", background=ROW_ALT_BG)
        r_tree_frame.pack(fill="both", expand=True)

        # Gantt Tab
        self.gantt_title = ttk.Label(self.tab_gantt, text="Gantt Timeline", font=("Segoe UI", 10, "bold"), foreground=DARK_GREEN)
        self.gantt_title.pack(anchor="w", pady=(0, 4))
        g_wrap = ttk.Frame(self.tab_gantt, relief="solid", borderwidth=1); g_wrap.pack(fill="both", expand=True)
        self.gantt_canvas = tk.Canvas(g_wrap, bg="#ffffff", highlightthickness=0)
        sb_x = ttk.Scrollbar(g_wrap, orient="horizontal", command=self.gantt_canvas.xview)
        self.gantt_canvas.configure(xscrollcommand=sb_x.set)
        sb_x.pack(side="bottom", fill="x"); self.gantt_canvas.pack(fill="both", expand=True)
        self.legend_frame = ttk.Frame(self.tab_gantt, padding=(2, 6)); self.legend_frame.pack(fill="x")
        self.draw_gantt("", [])

        # Comparison Tab
        self.banner = tk.Frame(self.tab_comp, bg="#eaf4ee", relief="solid", bd=1, highlightbackground=PRIMARY_GREEN)
        self.banner.pack(fill="x", pady=(0, 6), ipady=4)
        self.banner_lbl = tk.Label(self.banner, text="Run 'Compare All' to evaluate algorithms.", font=("Segoe UI", 9, "bold"), fg=DARK_GREEN, bg="#eaf4ee")
        self.banner_lbl.pack()

        c_box = ttk.LabelFrame(self.tab_comp, text=" Cross-Algorithm Comparison ", padding=6); c_box.pack(fill="x", pady=(0, 6))
        c_cols = [("Algorithm", "Algorithm"), ("AvgWT", "Avg Waiting"), ("AvgTAT", "Avg Turnaround"), ("AvgRT", "Avg Response"), ("CS", "Context Switches")]
        c_frame, self.comp_tree = make_tree(c_box, c_cols, {"Algorithm": 160, "AvgWT": 110, "AvgTAT": 120, "AvgRT": 110, "CS": 110}, scroll=False)
        self.comp_tree.tag_configure("even", background="#ffffff")
        self.comp_tree.tag_configure("odd", background=ROW_ALT_BG)
        self.comp_tree.tag_configure("winner", background="#dcfce7", foreground=DARK_GREEN, font=("Segoe UI", 9, "bold"))
        c_frame.pack(fill="x", expand=True)

        split = ttk.PanedWindow(self.tab_comp, orient="horizontal"); split.pack(fill="both", expand=True)
        exp_f = ttk.LabelFrame(split, text=" Workload Analysis ", padding=4); split.add(exp_f, weight=1)
        self.exp_text = scrolledtext.ScrolledText(exp_f, wrap="word", font=("Consolas", 8), bg="#ffffff"); self.exp_text.pack(fill="both", expand=True)
        chart_f = ttk.LabelFrame(split, text=" Metric Charts ", padding=4); split.add(chart_f, weight=2)
        self.chart_box = ttk.Frame(chart_f); self.chart_box.pack(fill="both", expand=True)

    # Enables/disables controls based on selected algorithm
    def on_algo_change(self):
        algo = self.algo_var.get()
        is_rr, is_prio = algo in ("Round Robin", "Compare All"), algo in ("Priority (Preemptive)", "Compare All")
        self.q_ent.config(state="normal" if is_rr else "disabled"); self.q_lbl.config(foreground=TEXT_DARK if is_rr else TEXT_MUTED)
        self.obj_cb.config(state="readonly" if algo == "Compare All" else "disabled"); self.obj_lbl.config(foreground=TEXT_DARK if algo == "Compare All" else TEXT_MUTED)
        self.prio_ent.config(state="normal" if is_prio else "disabled"); self.prio_lbl.config(foreground=TEXT_DARK if is_prio else TEXT_MUTED)
        self.proc_tree["displaycolumns"] = ("PID", "Arrival", "Burst", "Priority") if is_prio else ("PID", "Arrival", "Burst")
        self.res_tree["displaycolumns"] = ("PID", "Arrival", "Burst", "Priority", "Completion", "Turnaround", "Waiting") if is_prio else ("PID", "Arrival", "Burst", "Completion", "Turnaround", "Waiting")

    self_on_algo_change = on_algo_change

    # Populates input fields from selected process row
    def on_select(self, e):
        sel = self.proc_tree.selection()
        if sel:
            v = self.proc_tree.item(sel[0])["values"]
            for entry, val in zip((self.pid_ent, self.arr_ent, self.burst_ent), v[:3]):
                entry.delete(0, "end"); entry.insert(0, str(val))
            if len(v) >= 4:
                self.prio_ent.delete(0, "end"); self.prio_ent.insert(0, str(v[3]))

    # Adds entered process to table
    def on_add(self):
        ok, res = validate_entry(self.pid_ent.get(), self.arr_ent.get(), self.burst_ent.get(), self.prio_ent.get(), [p[0] for p in self.processes])
        if not ok: return messagebox.showerror("Validation Error", res)
        self.processes.append(res)
        self.proc_tree.insert("", "end", values=res, tags=("even" if len(self.processes) % 2 == 1 else "odd",))
        for e in (self.pid_ent, self.arr_ent, self.burst_ent, self.prio_ent): e.delete(0, "end")
        self.pid_ent.insert(0, str(max(p[0] for p in self.processes) + 1))
        self.status.config(text=f"Added Process P{res[0]}")

    # Deletes selected process
    def on_del(self):
        sel = self.proc_tree.selection()
        if not sel: return messagebox.showwarning("Notice", "Select a process to delete.")
        for i in sel:
            pid = self.proc_tree.item(i)["values"][0]
            self.processes = [p for p in self.processes if p[0] != pid]
            self.proc_tree.delete(i)
        self.status.config(text="Selected process removed.")

    # Clears all processes
    def on_clear(self):
        self.processes.clear()
        self.proc_tree.delete(*self.proc_tree.get_children())
        for e in (self.pid_ent, self.arr_ent, self.burst_ent, self.prio_ent): e.delete(0, "end")
        self.status.config(text="All processes cleared.")

    # Loads dataset from CSV file
    def on_load_csv(self):
        path = filedialog.askopenfilename(initialdir=os.getcwd(), filetypes=[("CSV Files", "*.csv"), ("All", "*.*")])
        if not path: return
        try: self.processes = load_csv(path)
        except Exception as err: return messagebox.showerror("CSV Error", str(err))
        self.proc_tree.delete(*self.proc_tree.get_children())
        for idx, p in enumerate(self.processes): self.proc_tree.insert("", "end", values=p, tags=("even" if idx % 2 == 0 else "odd",))
        self.status.config(text=f"Loaded {len(self.processes)} processes from {os.path.basename(path)}")

    # Resets output displays and figures
    def on_reset(self):
        for tree in (self.res_tree, self.comp_tree): tree.delete(*tree.get_children())
        for card in (self.card_wt, self.card_tat, self.card_rt): card.val.config(text="—")
        self.draw_gantt("", [])
        self.banner.config(bg="#eaf4ee", highlightbackground=PRIMARY_GREEN)
        self.banner_lbl.config(text="Run 'Compare All' to evaluate algorithms.", fg=DARK_GREEN, bg="#eaf4ee")
        self.exp_text.config(state="normal"); self.exp_text.delete("1.0", "end")
        self.exp_text.insert("end", "Workload explanation will appear here after Compare All.\n")
        self.exp_text.config(state="disabled")
        if self.chart_canvas: self.chart_canvas.get_tk_widget().destroy(); self.chart_canvas = None
        self.status.config(text="Reset complete — Ready")

    # Helper to populate Results tab and metrics cards
    def update_results_tab(self, res, title):
        self.res_tree.delete(*self.res_tree.get_children())
        for idx, row in enumerate(normalize_result_rows(res["name"], res["data"], self.processes)):
            self.res_tree.insert("", "end", values=row, tags=("even" if idx % 2 == 0 else "odd",))
        self.card_wt.val.config(text=f"{res['avg_wt']:.2f}")
        self.card_tat.val.config(text=f"{res['avg_tat']:.2f}")
        self.card_rt.val.config(text=f"{res['avg_rt']:.2f}")
        self.draw_gantt(title, res["gantt"])

    # Validates and launches execution
    def on_run(self):
        algo, q_str = self.algo_var.get(), self.quantum_var.get()
        ok, res = validate_run(self.processes, algo, q_str)
        if not ok: return messagebox.showerror("Validation Error", res)
        try:
            if algo == "Compare All": self.execute_compare(res)
            else: self.execute_single(algo, res)
        except Exception as err: messagebox.showerror("Error", f"Execution error: {err}")

    # Executes single algorithm and updates results and Gantt tabs
    def execute_single(self, algo, q):
        res = run_algorithm(algo, self.processes, q)
        self.update_results_tab(res, algo)
        self.notebook.select(self.tab_results)
        self.status.config(text=f"{algo} complete | Avg WT: {res['avg_wt']:.2f}, TAT: {res['avg_tat']:.2f}, RT: {res['avg_rt']:.2f}")

    # Executes Compare All and updates comparison dashboard
    def execute_compare(self, q):
        obj = self.obj_var.get()
        results, winners, exp, key = run_compare_all(self.processes, q, obj)
        w_names, b_val = ", ".join(w["name"] for w in winners), winners[0][key]
        is_tie = len(winners) > 1
        self.banner.config(bg="#f0fdf4" if is_tie else "#eaf4ee", highlightbackground="#15803d" if is_tie else PRIMARY_GREEN)
        self.banner_lbl.config(
            text=f"🤝 TIE: {w_names} | Equal {obj}: {b_val:.2f} time units" if is_tie else f"🏆 WINNER: {w_names} | Lowest {obj}: {b_val:.2f} time units",
            fg=DARK_GREEN, bg="#f0fdf4" if is_tie else "#eaf4ee"
        )
        self.comp_tree.delete(*self.comp_tree.get_children())
        b_wt, b_tat = min(r["avg_wt"] for r in results), min(r["avg_tat"] for r in results)
        b_rt, b_cs = min(r["avg_rt"] for r in results), min(r["context_switches"] for r in results)
        for idx, r in enumerate(results):
            tag = ("winner",) if any(w["name"] == r["name"] for w in winners) else ("even" if idx % 2 == 0 else "odd",)
            self.comp_tree.insert("", "end", values=(
                r["name"],
                f"{r['avg_wt']:.2f}" + (" [Best]" if abs(r["avg_wt"] - b_wt) < 1e-9 else ""),
                f"{r['avg_tat']:.2f}" + (" [Best]" if abs(r["avg_tat"] - b_tat) < 1e-9 else ""),
                f"{r['avg_rt']:.2f}" + (" [Best]" if abs(r["avg_rt"] - b_rt) < 1e-9 else ""),
                f"{r['context_switches']}" + (" [Lowest]" if r["context_switches"] == b_cs else ""),
            ), tags=tag)

        self.exp_text.config(state="normal"); self.exp_text.delete("1.0", "end"); self.exp_text.insert("end", exp); self.exp_text.config(state="disabled")
        self.render_chart(results)
        self.update_results_tab(winners[0], f"Winner: {winners[0]['name']}")
        self.notebook.select(self.tab_comp)
        self.status.config(text=f"Compare All complete — Winner: {w_names}")

    # Renders embedded grouped bar chart for comparison tab
    def render_chart(self, results):
        for w in self.chart_box.winfo_children(): w.destroy()
        names, x, w = [r["name"] for r in results], np.arange(len(results)), 0.22
        fig = Figure(figsize=(6.8, 3.0), dpi=95, facecolor="#ffffff")
        ax1, ax2 = fig.add_subplot(121), fig.add_subplot(122)

        r1 = ax1.bar(x - w, [r["avg_wt"] for r in results], w, label="Avg WT", color="#3b82f6")
        r2 = ax1.bar(x, [r["avg_tat"] for r in results], w, label="Avg TAT", color="#10b981")
        r3 = ax1.bar(x + w, [r["avg_rt"] for r in results], w, label="Avg RT", color="#f59e0b")
        ax1.set_title("Performance Metrics", fontsize=9, fontweight="bold"); ax1.set_xticks(x); ax1.set_xticklabels([n.split()[0] for n in names], fontsize=8)
        ax1.legend(fontsize=7); ax1.grid(axis="y", linestyle="--", alpha=0.5)

        r4 = ax2.bar(x, [r["context_switches"] for r in results], w * 1.5, label="CS", color="#8b5cf6")
        ax2.set_title("Context Switches", fontsize=9, fontweight="bold"); ax2.set_xticks(x); ax2.set_xticklabels([n.split()[0] for n in names], fontsize=8)
        ax2.grid(axis="y", linestyle="--", alpha=0.5)

        for rects, ax, fmt in [(r1, ax1, "{:.2f}"), (r2, ax1, "{:.2f}"), (r3, ax1, "{:.2f}"), (r4, ax2, "{:d}")]:
            for r in rects:
                h = r.get_height()
                ax.annotate(fmt.format(h if "{:.2f}" in fmt else int(h)), (r.get_x() + r.get_width() / 2, h), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7)
        fig.tight_layout()
        self.chart_canvas = FigureCanvasTkAgg(fig, master=self.chart_box)
        self.chart_canvas.draw(); self.chart_canvas.get_tk_widget().pack(fill="both", expand=True)

    # Renders timeline blocks and color legend on Gantt canvas
    def draw_gantt(self, title, gantt):
        c = self.gantt_canvas; c.delete("all")
        for w in self.legend_frame.winfo_children(): w.destroy()
        self.gantt_title.config(text=f"Gantt Timeline — {title}" if title else "Gantt Timeline")
        if not gantt:
            c.create_text(300, 100, text="No execution data. Select an algorithm and click Run.", fill="#94a3b8", font=("Segoe UI", 10, "italic"))
            return
        total_t = max(end for _, _, end in gantt)
        scale = max(40, min(80, int(650 / max(total_t, 1))))
        c.config(scrollregion=(0, 0, 50 + total_t * scale + 50, 160))

        timeline, cur, has_idle = [], 0, False
        for pid, s, e in gantt:
            if s > cur: timeline.append(("Idle", cur, s)); has_idle = True
            timeline.append((pid, s, e)); cur = e

        ticks = {0}
        for pid, s, e in timeline:
            x1, x2 = 40 + s * scale, 40 + e * scale
            ticks.update([s, e])
            if pid == "Idle":
                c.create_rectangle(x1, 30, x2, 80, fill=IDLE_BG, outline="#94a3b8", dash=(3, 3), width=1)
                c.create_text((x1 + x2) / 2, 55, text="Idle", fill="#64748b", font=("Segoe UI", 9, "italic"))
            else:
                col = PROCESS_COLORS[(pid - 1) % len(PROCESS_COLORS) if isinstance(pid, int) else hash(str(pid)) % len(PROCESS_COLORS)]
                c.create_rectangle(x1, 30, x2, 80, fill=col, outline="#1e293b", width=1.5)
                c.create_text((x1 + x2) / 2, 55, text=f"P{pid}", fill="#ffffff", font=("Segoe UI", 9, "bold"))

        c.create_line(40, 81, 40 + total_t * scale, 81, fill="#334155", width=2)
        for t in sorted(ticks):
            tx = 40 + t * scale
            c.create_line(tx, 81, tx, 87, fill="#334155", width=1.5)
            c.create_text(tx, 98, text=str(t), fill="#0f172a", font=("Segoe UI", 8, "bold"))

        ttk.Label(self.legend_frame, text="Legend:", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 6))
        pids = sorted(list({p for p, _, _ in gantt}), key=lambda x: int(x) if str(x).isdigit() else str(x))
        items = [(p, PROCESS_COLORS[(p - 1) % len(PROCESS_COLORS) if isinstance(p, int) else hash(str(p)) % len(PROCESS_COLORS)], f"P{p}") for p in pids]
        if has_idle: items.append(("Idle", IDLE_BG, "Idle"))
        for _, col, lbl in items:
            tk.Canvas(self.legend_frame, width=12, height=12, bg=col, highlightthickness=1, highlightbackground="#334155").pack(side="left", padx=(3, 2))
            ttk.Label(self.legend_frame, text=lbl).pack(side="left", padx=(0, 8))

    # Aliases for compatibility
    on_add_process = on_add
    on_delete_selected = on_del
    on_clear_all = on_clear
    on_algorithm_change = on_algo_change

# --- APPLICATION LAUNCHER ---

def main():
    root = tk.Tk()
    app = SchedulerApp(master=root)
    root.mainloop()

if __name__ == "__main__":
    main()
