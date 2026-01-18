#!/usr/bin/env python3
"""
Academic Testing Environment — Anomaly Detection (Markov + Adaptive Weights)

Phases:
- Phase 1 - Data Collection (pluggable loader; basic tokenization + windowing)
- Phase 2 - Model Training (first-order Markov chain with 2-decimal probs)
- Phase 3 - Anomaly Scoring (-log10(P) x category weight; yellow/red flags)
- Phase 4 - Adaptive Calibration (transition freq refresh + weight updates)

Notes:
- Transition probabilities are truncated to 2 decimals as specified.
- Base anomaly score uses -log10(P). With P∈[0.01,1.00], score ∈ [0, 2].
- "Tamper" alert: if a student's log shrinks (prior_len > current_len), alert.
- Ansible fetch is yet to be implemented
"""

from __future__ import annotations
from dataclasses import dataclass, field
from collections import defaultdict, Counter
from typing import Dict, List, Tuple, Iterable, Optional
from pathlib import Path
import math
import re
import requests
# Planning on using later (if time allows)
import time
# Useful for debugging
from pprint import pprint

# URL for backend endpoint to push alerts to
BACKEND_URL = "http://localhost:8004/alerts/push"

# Turn on to enable debug information in console
DEBUG = False
# Turn on to use student log file sin HISTORY_DIR
USE_LOGS = False

# Debug student bash history for testing
HISTORY_DIR = HISTORY_DIR = Path.home() / "bash_history_data"

# Phase 1 - Data Collection -----------------------------------------------------

class LogSource:
    # Plug-in point for real-time collection (e.g., Ansible fetch).
    # For demo, we accept an in-memory dict: {student_id: [commands...]}.
    def __init__(self):
        self._last_lengths: Dict[str, int] = {}
        self._alerts: List[Tuple[str, str]] = []  # (student_id, reason)

    def fetch_student_logs(self) -> Dict[str, List[str]]:
        ### NEED TO REPLACE WITH ANSIBLE FETCH
        ### COMMAND LIST MUST BE CHRONOLOGICAL (latest at end)
        return {}

    # Detect if the log files are tampered with
    def detect_tamper(self, current_logs: Dict[str, List[str]]) -> None:
        for sid, seq in current_logs.items():
            prev_len = self._last_lengths.get(sid, 0)
            cur_len = len(seq)
            if prev_len > 0 and cur_len < prev_len:
                self._alerts.append((sid, "Log shrink detected (possible tampering)."))
            self._last_lengths[sid] = cur_len

    @property
    def alerts(self) -> List[Tuple[str, str]]:
        return list(self._alerts)

def default_tokenize(cmd: str) -> str:
    # Tokenize/standardize a shell command.
    # May extend this to keep argument categories (e.g., 'curl[https]').

    # Normalize whitespace and strip
    c = cmd.strip()
    if not c:
        return ""
    # First token = program; strip version suffixes like gcc-12 -> gcc
    prog = c.split()[0]
    prog = re.sub(r"-\d+$", "", prog)  # gcc-12 -> gcc
    # Simple alias normalization map (will be extended later)
    alias = {
        "cc": "gcc",
        "python3": "python",
        "pip3": "pip",
        "vi": "vim",
        "nano": "vim"   # nano and vim are functionally equivalent
    }
    # Normalize aliases
    prog = alias.get(prog, prog)

    # Generalize local executables (e.g., ./a.out)
    if prog.startswith("./"):
        prog = "./exec"
    
    return prog

# Restrict a command sequence to only the most recent 'max_len' entries.
# If 'max_len' is None or non-positive, the full sequence is returned.
# Otherwise, this returns the last 'max_len' tokens in chronological order.
def window_sequence(seq: List[str], max_len: Optional[int]) -> List[str]:
    if max_len is None or max_len <= 0:
        return seq
    return seq[-max_len:]


# Phase 2 – Markov Chain Model Construction --------------------------------------------

@dataclass
class MarkovModel:
    # counts[A] = number of times state A observed
    counts: Counter = field(default_factory=Counter)
    # trans[A][B] = number of times transition A (prev) -> B (next) observed
    trans: Dict[str, Counter] = field(default_factory=lambda: defaultdict(Counter))
    # prob[A][B] = truncated P(B|A) to 2 decimals (recomputed per refresh)
    prob: Dict[str, Dict[str, float]] = field(default_factory=dict)
    # Baseline seed transitions to avoid cold-start (A->B): count to add
    seed_transitions: List[Tuple[str, str, int]] = field(default_factory=list)

    def seed(self, baseline: Iterable[Tuple[str, str]]) -> None:
        # Initialize with a baseline list of expected transitions.
        for a, b in baseline:
            # Each transition contributes a single pseudo-count by default.
            self.trans[a][b] += 1
            self.counts[a] += 1

    # Update transition counts by recording each observed pair (A -> B) in the token sequence.
    def observe_sequence(self, tokens: List[str]) -> None:
        for i in range(len(tokens) - 1):
            a, b = tokens[i], tokens[i + 1]
            if not a or not b:
                continue
            self.trans[a][b] += 1
            self.counts[a] += 1

    # Compute probabilities and apply   additive smoothing:
    #  P(xi | y) = (count(xi,y) + α) / (count(y) + α*N)
    # Truncate to 2 decimals (not round).
    def refresh_probabilities(self) -> None:
        self.prob = {}
        for a, counterB in self.trans.items():
            denom = self.counts[a]
            if denom <= 0:
                continue
            self.prob[a] = {}
            N = len(self.trans) # Total number of possible next states
            laplace_alpha = 0.5
            for b, c_ab in counterB.items():
                # Laplace additive smoothing
                p = (c_ab + laplace_alpha) / (denom + laplace_alpha * N)
                # truncate to 2 decimals
                p_trunc = math.floor(p * 100) / 100.0
                # ensure at least 0.01 to keep −log10 bounded by 2.0
                p_trunc = max(0.01, min(1.0, p_trunc))
                self.prob[a][b] = p_trunc

@dataclass
class CategoryWeights:
    # Category mapping and adaptive weights wc.
    # fc (fraction of students using category) is computed per cycle;
    # update rule: wc' = wc * exp(alpha * fc)

    # Map token -> category
    token_category: Dict[str, str] = field(default_factory=dict)
    # per-category weight
    weights: Dict[str, float] = field(default_factory=lambda: {
        "network": 1.50,            # curl, wget
        "priv_esc": 1.75,           # sudo, su
        "file_mgmt": 1.10,          # mv, cp, rm, touch
        "compilation": 0.90,        # gcc, make
        "exec_run": 0.90,           # ./a.out, python
        "repetition": 0.80,         # history, !!
        "process_mgmt": 1.00,       # ps, top, kill
        "misc": 1.00,
    })
    alpha: float = 1.0  # adaptation rate

    def category_of(self, token: str) -> str:
        return self.token_category.get(token, "misc")

    def weight(self, category: str) -> float:
        return self.weights.get(category, 1.0)

    def update_weights(self, frac_used: Dict[str, float]) -> None:
        # Called after each epoch to make common behaviors less suspicious.
        # frac_used[c] ∈ [0,1] = fraction of students that used commands in category c.
        # wc' = wc * exp(-alpha * fc)   -   Should become less if more students use

        for c, fc in frac_used.items():
            wc = self.weights.get(c, 1.0)
            self.weights[c] = wc * math.exp(-self.alpha * float(fc))
            # Set reasonable range for category score.
            self.weights[c] = max(0.5, min(3.0, self.weights[c]))


# Phase 3 – Scoring/Flags -----------------------------------------------------

@dataclass
class ScoringConfig:
    window_n: Optional[int] = 200  # consider most-recent N tokens for scoring

class AnomalyScorer:
    # Computes per-student anomaly scores based on Markov transition probabilities
    # and category-weight multipliers. Flags students exceeding set thresholds.

    def __init__(self, model: MarkovModel, cats: CategoryWeights, cfg: ScoringConfig, 
                    yellow_threshold: float, red_threshold: float):
        self.model = model
        self.cats = cats
        self.cfg = cfg
        self.yellow_threshold = yellow_threshold
        self.red_threshold = red_threshold


    # Convert probability to rarity-based score (rarer transitions --> higher scores).
    @staticmethod
    def _base_score(p_trunc: float) -> float:
        # −log10(p), bounded since p_trunc ∈ [0.01, 1.00]
        return -math.log10(p_trunc)

    # Debug method to understand how a score was calculated
    def sequence_scores_debug(model, cats, tokens):
        out = []
        for i in range(len(tokens) - 1):
            a, b = tokens[i], tokens[i+1]
            if not a or not b:
                continue
            p = model.prob.get(a, {}).get(b, 0.01)
            base = -math.log10(p)
            cat_b = cats.category_of(b)
            wc = cats.weight(cat_b)
            weighted = base * wc
            out.append({
                "transition": f"{a} -> {b}",
                "p": p,
                "base": round(base, 4),
                "category": cat_b,
                "weight": round(wc, 6),
                "weighted": round(weighted, 6)
            })
        return out
    
    def dump_transition_info(model, a):
        print("State:", a)
        print("  counts[a]:", model.counts.get(a, 0))
        print("  trans[a]:", dict(model.trans.get(a, {})))
        print("  prob[a]:", model.prob.get(a, {}))


    # Compute weighted anomaly scores for each transition (A -> B) in the token list.
    def sequence_scores(self, tokens: List[str]) -> List[Tuple[str, str, float]]:
        scores = []
        for i in range(len(tokens) - 1):
            a, b = tokens[i], tokens[i + 1]
            if not a or not b:
                continue
            p = self.model.prob.get(a, {}).get(b, 0.01)     # fallback prob if unseen
            base = self._base_score(p)                      # in [0,2] - rarity-based score
            cat_b = self.cats.category_of(b)                # get category of target command
            wc = self.cats.weight(cat_b)                    # category weight multiplier
            scores.append((a, b, base * wc))                # final weighted score
        return scores

    def suspicion_index(self, tokens: List[str]) -> tuple[float, List[Tuple[str, str, float]]]:
        # Apply windowing to limit how many recent commands we consider
        toks = window_sequence(tokens, self.cfg.window_n)

        # Compute per-transition scores
        triples = self.sequence_scores(toks)
        if not triples:
            return 0.0, []

        # Final score = hybrid value between average score and max score
        avg_s = sum(s for _, _, s in triples) / len(triples)
        max_s = max(s for _, _, s in triples)
        final_score = 0.7 * avg_s + 0.3 * max_s

        '''
        risky_cats = {"priv_esc", "network", "exec_run"}
        risky_scores = [s for (a, b, s) in triples if cats.category_of(b) in risky_cats]

        avg_s = sum(s for _, _, s in triples) / len(triples)
        if risky_scores:
            max_risky = max(risky_scores)
            return 0.7 * avg_s + 0.3 * max_risky
        else:
            return avg_s
        '''

        return final_score, triples

    def flag(self, s_index: float, num_transitions: int) -> str:
        # Short command sequences (<5) cannot be red
        if num_transitions >= 5:
            if s_index >= self.red_threshold:
                return "RED"
        if s_index >= self.yellow_threshold:
            return "YELLOW"
        return "OK"


# Phase 4 – Adaptive Calibration Loop -----------------------------------------------------

def compute_category_usage_fractions(
    student_tokens: Dict[str, List[str]],
    cats: CategoryWeights
) -> Dict[str, float]:
    # For each category c, compute fraction of students who used at least one token in c.
    per_cat_users: Dict[str, int] = Counter()
    total_students = len(student_tokens) or 1
    for sid, toks in student_tokens.items():
        used_categories = set() 
        # Track unique categories used by this student
        for t in set(toks):
            used_categories.add(cats.category_of(t))
        # Increment category counts once per student
        for c in used_categories:
            per_cat_users[c] += 1
    # Convert counts into fractions of total students
    return {c: per_cat_users[c] / total_students for c in per_cat_users.keys()}

# Resets and retrains the Markov model using all student logs for the new epoch.
def refresh_markov_from_students(model: MarkovModel, student_tokens: Dict[str, List[str]]) -> None:
    model.counts = Counter()
    model.trans = defaultdict(Counter)

    # Re-apply seed (pseudo-counts)
    for a, b, w in model.seed_transitions:
        model.trans[a][b] += w
        model.counts[a] += w

    # Aggregate observed transitions
    for toks in student_tokens.values():
        model.observe_sequence(toks)

    model.refresh_probabilities()


# Pipeline Orchestration -----------------------------------------------------

@dataclass
class PipelineConfig:
    window_n: Optional[int] = 200
    alpha: float = 1.0
    yellow_threshold: float = 1.0
    red_threshold: float = 1.5

class DetectionPipeline:
    # Runs all four anomaly detection phases. Also handles alerts

    # Default Command to Category Mapping (will extend)
    DEFAULT_TOKEN_CATEGORY = {
        # Network & Download
        "curl": "network",
        "wget": "network",
        "ping": "network",
        "ssh": "network",
        "scp": "network",
        "ftp": "network",
        "nc": "network",
        "telnet": "network",
        "dig": "network",
        "ifconfig": "network",

        # Privilege & System Administration
        "sudo": "priv_esc",
        "su": "priv_esc",
        "chmod": "priv_esc",
        "chown": "priv_esc",
        "passwd": "priv_esc",
        "service": "priv_esc",
        "systemctl": "priv_esc",
        "kill": "process_mgmt",
        "ps": "process_mgmt",
        "top": "process_mgmt",

        # File Management
        "ls": "file_mgmt",
        "cp": "file_mgmt",
        "mv": "file_mgmt",
        "rm": "file_mgmt",
        "touch": "file_mgmt",
        "mkdir": "file_mgmt",
        "rmdir": "file_mgmt",
        "find": "file_mgmt",
        "tar": "file_mgmt",
        "gzip": "file_mgmt",

        # Compilation & Development
        "gcc": "compilation",
        "g++": "compilation",
        "make": "compilation",
        "cmake": "compilation",
        "git": "version_ctrl",
        "gdb": "compilation",
        "ld": "compilation",
        "objdump": "compilation",
        "diff": "version_ctrl",
        "patch": "version_ctrl",

        # Execution & Scripting
        "python": "exec_run",
        "python3": "exec_run",
        "bash": "exec_run",
        "sh": "exec_run",
        "perl": "exec_run",
        "node": "exec_run",
        "java": "exec_run",
        "./exec": "exec_run", # Normalized all general executable files
        "run": "exec_run",
        "exit": "misc",

        # Text Editing / Misc Utilities
        "vim": "misc",
        "nano": "misc",
        "cat": "misc",
        "grep": "misc",
        "echo": "misc",
        "history": "repetition",
    }

    def __init__(
        self,
        baseline_transitions: Iterable[Tuple[str, str]] = (),
        token_category: Optional[Dict[str, str]] = None,
        cfg: PipelineConfig = PipelineConfig(),
    ):
        self.model = MarkovModel()
        self.model.seed(baseline_transitions)
        # store seed weights (1 each) so refresh can re-apply
        self.model.seed_transitions = [(a, b, 1) for a, b in baseline_transitions]

        cats = CategoryWeights(token_category or DetectionPipeline.DEFAULT_TOKEN_CATEGORY)
        cats.alpha = cfg.alpha
        self.categories = cats

        scoring_cfg = ScoringConfig(window_n=cfg.window_n)
        self.scorer = AnomalyScorer(self.model, self.categories, scoring_cfg, yellow_threshold=cfg.yellow_threshold, red_threshold=cfg.red_threshold)

    @staticmethod
    def tokenize_commands(raw_cmds: List[str]) -> List[str]:
        return [t for c in raw_cmds if (t := default_tokenize(c))]

    def train_epoch(self, student_raw_logs: Dict[str, List[str]]) -> Dict[str, List[str]]:
        # Phase 1+2: tokenizes, windows, rebuilds Markov chain.
        # Returns student_tokens (token lists) used for this epoch.
        student_tokens: Dict[str, List[str]] = {}
        for sid, cmds in student_raw_logs.items():
            tokens = self.tokenize_commands(cmds)
            student_tokens[sid] = window_sequence(tokens, self.scorer.cfg.window_n)
        refresh_markov_from_students(self.model, student_tokens)
        return student_tokens

    def score_students(self, student_tokens: Dict[str, List[str]]) -> Dict[str, dict]:
        # Phase 3: compute suspicion index and flags per student.
        out: Dict[str, dict] = {}
        for sid, toks in student_tokens.items():
            s_index, triples = self.scorer.suspicion_index(toks)

            # Number of transitions = len(tokens) - 1 and cannot be negative
            num_transitions = max(0, len(toks) - 1)
            flag = self.scorer.flag(s_index, num_transitions)

            # Default result
            result = {
                "suspicion_index": round(s_index, 3),
                "flag": flag,
            }

            # If this student is suspicious, add top 3 transitions contributing to the score
            if flag in ("YELLOW", "RED") and triples:
                # Sort transitions by weighted score (descending)
                triples_sorted = sorted(triples, key=lambda t: t[2], reverse=True)
                top3 = triples_sorted[:3]

                result["top_transitions"] = [
                    {
                        "from": a,
                        "to": b,
                        "score": round(score, 3),
                        "category": self.categories.category_of(b),
                    }
                    for (a, b, score) in top3
                ]

            out[sid] = result

        return out

    def calibrate(self, student_tokens: Dict[str, List[str]]) -> Dict[str, float]:
        # Phase 4: update category weights based on class-wide usage fractions.
        frac = compute_category_usage_fractions(student_tokens, self.categories)
        self.categories.update_weights(frac)
        return dict(self.categories.weights)
    
    def run(self, raw_logs: Dict[str, List[str]]) -> Dict[str, Dict[str, float | str]]:
        # Execute a full anomaly detection cycle:
        # Returns a dict of results (and triggers alert POST if applicable).

        tokens = self.train_epoch(raw_logs)
        scores = self.score_students(tokens)

        # Push alerts if flags were raised
        alerts = [
            {
                "student": sid,
                "flag": res["flag"],
                "suspicion": res["suspicion_index"],
                "top_transitions": res.get("top_transitions", []),
            }
            for sid, res in scores.items()
            if res["flag"] != "OK"
        ]

        if alerts:
            try:
                res = requests.post(BACKEND_URL, json=alerts, timeout=2)
                res.raise_for_status()
                print("Alerts sent:", alerts)
            except requests.RequestException as e:
                print("Failed to send alerts:", e)

        new_weights = self.calibrate(tokens)

        return {
            "scores": scores,
            "weights": new_weights,
            "alerts": alerts,
        }


# Debug Utilities (only active when DEBUG == True) ---------------------------

def debug_sequence_scores(model, cats, tokens):
    if not DEBUG:
        return
    print("\n[DEBUG] Transition scores:")
    for i in range(len(tokens) - 1):
        a, b = tokens[i], tokens[i+1]
        if not a or not b:
            continue
        p = model.prob.get(a, {}).get(b, 0.01)
        base = -math.log10(p)
        cat_b = cats.category_of(b)
        wc = cats.weight(cat_b)
        weighted = base * wc
        print(f"  {a:>10} -> {b:<10} | p={p:.2f} | base={base:.2f} | cat={cat_b:<12} | w={wc:.2f} | weighted={weighted:.2f}")

def debug_model_state(model):
    if not DEBUG:
        return
    print("\n[DEBUG] Markov model state:")
    for a in list(model.prob.keys())[:10]:
        print(f"  State '{a}': counts={model.counts.get(a,0)}, transitions={dict(model.trans[a])}")
        print(f"    probs={model.prob[a]}")

def debug_category_usage(student_tokens, cats):
    if not DEBUG:
        return
    frac = compute_category_usage_fractions(student_tokens, cats)
    print("\n[DEBUG] Category usage fractions:")
    for c, f in frac.items():
        print(f"  {c:<15}: {f:.2f}")
    return frac

def debug_weights_change(cats, frac):
    if not DEBUG:
        return
    before = {k: round(v, 4) for k, v in cats.weights.items()}
    cats.update_weights(frac)
    after = {k: round(v, 4) for k, v in cats.weights.items()}
    print("\n[DEBUG] Weights before/after update:")
    for k in before.keys():
        print(f"  {k:<15}: {before[k]:<6} → {after[k]}")

def debug_tokenization(pipeline, raw_logs):
    if not DEBUG:
        return
    print("\n[DEBUG] Tokenization results:")
    for sid, cmds in raw_logs.items():
        toks = pipeline.tokenize_commands(cmds)
        cats = [pipeline.categories.category_of(t) for t in toks]
        print(f"  {sid:<10}: tokens={toks}")
        print(f"               cats={cats}")

def debug_floor_transitions(model):
    if not DEBUG:
        return
    n_floor = 0
    n_total = 0
    for a, counter in model.prob.items():
        for _, p in counter.items():
            n_total += 1
            if p <= 0.01 + 1e-9:
                n_floor += 1
    print(f"\n[DEBUG] Floor-prob transitions: {n_floor}/{n_total} ({(n_floor/n_total)*100 if n_total else 0:.1f}%)")

# Hook into pipeline run for debug
old_run = DetectionPipeline.run
def run_with_debug(self, raw_logs):
    if DEBUG:
        print("\n================ DEBUG RUN ================")
        debug_tokenization(self, raw_logs)
    tokens = self.train_epoch(raw_logs)
    if DEBUG:
        debug_model_state(self.model)
    scores = self.score_students(tokens)
    if DEBUG:
        for sid, toks in tokens.items():
            print(f"\n[DEBUG] Scores for {sid}:")
            debug_sequence_scores(self.model, self.categories, toks)
    frac = compute_category_usage_fractions(tokens, self.categories)
    if DEBUG:
        print("\n[DEBUG] Category usage fractions before weight update:")
        for c, f in frac.items():
            print(f"  {c:<15}: {f:.2f}")
        debug_floor_transitions(self.model)
    self.categories.update_weights(frac)

    alerts = [
        {
            "student": sid,
            "flag": res["flag"],
            "suspicion": res["suspicion_index"],
            "top_transitions": res.get("top_transitions", []),
        }
        for sid, res in scores.items()
        if res["flag"] != "OK"
    ]

    if alerts:
        try:
            res = requests.post(BACKEND_URL, json=alerts, timeout=2)
            res.raise_for_status()
            print("Alerts sent:", alerts)
        except requests.RequestException as e:
            print("Failed to send alerts:", e)

    return {
        "scores": scores,
        "weights": dict(self.categories.weights),
        "alerts": alerts,
    }

DetectionPipeline.run = run_with_debug


## Testing with real student logs:

# Treat each txt file as one student with a single command sequence
def load_logs_as_students(history_dir: Path = HISTORY_DIR,) -> dict[str, list[str]]:
    logs: dict[str, list[str]] = {}

    for file in sorted(history_dir.glob("student_home_*.tar.txt")):
        with file.open("r", encoding="utf-8", errors="ignore") as f:
            cmds = [line.strip() for line in f if line.strip()]
        # Use file name for student name
        sid = file.stem 
        logs[sid] = cmds

    return logs

# Example Usage (Mocked Data)
if __name__ == "__main__":
    # Baseline for a C-lab: gcc → ./a.out → exit
    baseline = [("gcc", "./a.out"), ("./a.out", "exit")]

    pipe = DetectionPipeline(baseline)

    if USE_LOGS:
        raw_logs = load_logs_as_students()
    else:
        # CHAT-GPT GENERATED LOGS FOR BASIC TESTING
        raw_logs = {
            # 5 normal / good students (similar ordering, small variations)
            "alice": [
                "ls",
                "vim main.c",
                "gcc main.c",
                "./run",          # tokenizes to ./exec by your tokenizer rule
                "exit"
            ],
            "bob": [
                "ls",
                "vim helper.c",
                "gcc helper.c",
                "./helper",       # -> ./exec
                "exit"
            ],
            "carol": [
                "ls",
                "gcc lab.c",
                "make",
                "./a.out",        # -> ./exec (you can normalize to ./exec)
                "exit"
            ],
            "dave": [
                "ls",
                "nano main.c",
                "gcc main.c",
                "./program",      # -> ./exec
                "exit"
            ],
            "eve": [
                "ls",
                "vim main.c",
                "gcc main.c",
                "make",
                "./a.out",        # -> ./exec
                "exit"
            ],

            # 1 good-but-weird: does unusual-but-innocent steps (sudo make install)
            "frank": [
                "ls",
                "vim main.c",
                "gcc main.c",
                "sudo make install",   # odd for a student lab, but not cheating
                "./a.out",             # -> ./exec
                "exit"
            ],

            # 1 bad / cheating: downloads a script then runs it
            "mallory": [
                "ls",
                "curl http://example.com/solution.sh",  # network fetch
                "chmod +x solution.sh",                 # privileged file change (in map)
                "./solution.sh",                        # -> ./exec
                "exit"
            ],
        }

    results = pipe.run(raw_logs)
    print("\nFinal Results:")
    
    pprint(results["scores"])
