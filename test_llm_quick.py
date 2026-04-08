import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scanner.env_scanner import EnvScanner
from scanner.project_scanner import ProjectScanner
from diagnosis.engine import DiagnosisEngine

env = EnvScanner()
proj = ProjectScanner()
machine_data = env.scan_machine()
project_data = proj.scan_project(".")

engine = DiagnosisEngine()
prompt = engine._build_prompt(machine_data, project_data)

print("PROMPT_LENGTH:", len(prompt))
print("MODEL:", engine.model)

start = time.time()
try:
    import ollama
    resp = ollama.chat(model=engine.model, messages=[{'role':'user','content':prompt}])
    raw = resp['message']['content']
    elapsed = round(time.time() - start, 2)
    print("OLLAMA_STATUS: SUCCESS")
    print("RESPONSE_TIME:", elapsed, "seconds")
    print("RAW_LENGTH:", len(raw))
    
    # Parse JSON from response
    cleaned = raw.strip()
    if cleaned.startswith('```'):
        cleaned = cleaned.split('```')[1]
        if cleaned.startswith('json'):
            cleaned = cleaned[4:]
    if '{' in cleaned:
        start_idx = cleaned.index('{')
        depth = 0
        end_idx = start_idx
        for i in range(start_idx, len(cleaned)):
            if cleaned[i] == '{': depth += 1
            elif cleaned[i] == '}':
                depth -= 1
                if depth == 0:
                    end_idx = i + 1
                    break
        parsed = json.loads(cleaned[start_idx:end_idx])
        print("PARSE_STATUS: SUCCESS")
        print("HEALTH_SCORE:", parsed.get('health_score'))
        print("ISSUES_COUNT:", len(parsed.get('issues', [])))
        print("SUMMARY:", parsed.get('summary'))
        for iss in parsed.get('issues', []):
            print("ISSUE:", iss.get('severity'), "-", iss.get('title'))
    else:
        print("PARSE_STATUS: NO_JSON_FOUND")
except Exception as e:
    print("OLLAMA_STATUS: FAILED")
    print("ERROR:", str(e))
