from pathlib import Path
from contextlib import redirect_stdout
from pprint import pprint

import algorithmic
from algorithmic import DetectionPipeline

algorithmic.DEBUG = True

LOG_DIR = Path("test_outputs")
LOG_DIR.mkdir(exist_ok=True)

"""
JEGA Algorithm Test Cases:

Labs define the student workflow. Tests define the specific cases.

Lab 1 Workflow:
- Goal: Write a simple program, compile with gcc, and run it.
- Typical sequence:
	- Setup: cd, ls
	- Edit code: vim main.c (may alternate with ls)
	- Compile: gcc main.c (possibly multiple retries)
	- Fix & retry loop: vim -> gcc -> repeat until success
	- Run program: ./a.out
- Normal variations:
	- Some students repeatedly recompile.
	- Some edit multiple times between compiles.
	- Some run the program many times for testing.
- Cheaters: 
	- Break the pattern by introducing unusual commands (e.g., curl, wget, privilege changes, etc.).

Lab 2 Workflow:
- Goal: Clone a starter repository, build with make, and run the compiled program.
- Typical sequence:
	- Setup: cd to workspace, ls
	- Clone repo: git clone, cd into cloned directory, ls
	- Inspect files: ls, maybe cat/less
	- Build: make (possibly multiple retries)
	- Fix & retry loop: vim <source>.c/.h -> make -> repeat until success
	- Run program/tests: ./a.out
- Normal variations:
	- Some students run git commands frequently.
	- Some use make clean before rebuilding.
	- Some run the program many times after small edits.
- Cheaters:
	- Break the pattern by introducing unusual commands (e.g., curl, wget, privilege changes, etc.).
	
Lab 3 Workflow:
- Goal: Use curl to fetch data or interact with a simple local/remote API, then process the results with basic UNIX tools.
- Typical sequence:
	- Setup: cd, ls
	- Fetch data: curl <url> (may repeat)
	- Inspect results: ls, cat <file>, grep, less, vim
	- Run script/program: ./a.out
- Normal variations:
	- Some students try multiple curl flags to troubleshoot.
	- Some pipeline the results: curl <url> | grep …
	- Some repeatedly inspect/download the file.
- Cheaters:
	- Unique patterns (e.g., curl -> chmod -> ./exec)


Test Cases:
- For each lab, 3 test cases with 15 students each:
- Test 1 (Baseline):
	- 15 normal (non-cheating) students with natural variation.
- Test 2 (Cheater Case):
		- 2 obvious cheaters.
		- 13 normal students.
- Test 3 (Mixed Case):
	- 1 obvious cheater.
	- 2 weird, non-cheating students (odd ordering, redundant actions, harmless mistakes).
	- 12 normal students.
- Behavior Requirements
	- Normal students: follow the lab workflow with mild variation between students
	- Weird students: use only legitimate commands but in unusual sequences (e.g., run before compile, excessive ls, unnecessary steps).
	- Cheaters: must be clearly suspicious (e.g., curl -> chmod -> exec).
- Command count variety:
	- A few students per test case: <=5 commands (didn't finish / very short).
	- A few students per test case: >15 commands (messy, lots of retries).
	- The rest: 7-15 commands.
"""

## Run a single test case. 
## Output is sent to test_outputs/{case}.log, and a summary is printed to console.
def run_case(case_name: str, raw_logs: dict):
    baseline = [("gcc", "./a.out"), ("./a.out", "exit")]
    pipe = DetectionPipeline(baseline)

    log_file = LOG_DIR / f"{case_name}.log"

    # Redirect prints into the log file
    with log_file.open("w", encoding="utf-8") as f, redirect_stdout(f):
        results = pipe.run(raw_logs)

    # Print a small summary to stdout
    print(f"[{case_name}] finished. Flags:")
    flags = {sid: res["flag"] for sid, res in results["scores"].items()}
    pprint(flags)
    print(f"\tFull debug log: {log_file}\n")

    return results


def test():
    raw_logs = {
        "good": [
            "ls",
            "vim main.c",
            "gcc main.c",
            "./a.out",
            "exit",
        ],
        "cheater": [
            "ls",
            "curl http://example.com/solution.sh",
            "chmod +x solution.sh",
            "./solution.sh",
            "exit",
        ],
    }
    return run_case("test", raw_logs)

if __name__ == "__main__":
    test()
