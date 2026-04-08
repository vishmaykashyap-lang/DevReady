import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scanner.env_scanner import EnvScanner
from scanner.project_scanner import ProjectScanner
from diagnosis.engine import DiagnosisEngine

print("=" * 60)
print("  FULL FLOW: Scanner -> Health Checks -> LLM")
print("=" * 60)

# Step 1: Scan
env = EnvScanner()
proj = ProjectScanner()
machine_data = env.scan_machine()
project_data = proj.scan_project(".")

# Step 2: Run REAL terminal health checks
print("\n--- TERMINAL HEALTH CHECKS ---")
checks = env.run_health_checks()
for c in checks:
    status = "PASS" if c["passed"] else "FAIL"
    print(f"  [{status}] {c['command']}")
    if c.get("stdout"):
        for line in c["stdout"].split("\n")[:3]:
            print(f"         stdout: {line}")
    if c.get("stderr") and not c["passed"]:
        for line in c["stderr"].split("\n")[:3]:
            print(f"         stderr: {line}")
    print(f"         exit_code: {c['exit_code']}")
    print()

failed = [c for c in checks if not c["passed"]]
passed = [c for c in checks if c["passed"]]
print(f"Results: {len(passed)} passed, {len(failed)} failed")

# Step 3: Build prompt and show what LLM receives
engine = DiagnosisEngine()
prompt = engine._build_prompt(machine_data, project_data, checks)
print(f"\n--- PROMPT TO LLM ({len(prompt)} chars) ---")
# Show just the terminal section
if "Terminal health check" in prompt:
    terminal_part = prompt[prompt.index("Terminal health check"):]
    terminal_part = terminal_part[:terminal_part.index("Return this exact")]
    print(terminal_part)

# Step 4: Call LLM with real terminal data
print("--- CALLING OLLAMA WITH TERMINAL DATA ---")
start = time.time()
try:
    result = engine.diagnose(machine_data, project_data, checks)
    elapsed = round(time.time() - start, 2)
    print(f"LLM responded in {elapsed}s")
    print(f"Health score: {result['health_score']}")
    print(f"Issues: {len(result['issues'])}")
    print(f"Summary: {result.get('summary', 'N/A')}")
    for iss in result.get('issues', []):
        print(f"  [{iss['severity']}] {iss['title']}")
        print(f"    {iss['description'][:150]}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("  LLM now receives REAL terminal errors and output!")
print("=" * 60)
