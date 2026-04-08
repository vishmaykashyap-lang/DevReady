#!/usr/bin/env python3
"""Verify Ollama LLM is ACTUALLY being called with real data."""

import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scanner.env_scanner import EnvScanner
from scanner.project_scanner import ProjectScanner
from diagnosis.engine import DiagnosisEngine

print("=" * 60)
print("  LLM VERIFICATION: Is Ollama actually talking?")
print("=" * 60)

# Step 1: Get real scan data
print("\n[1] Scanning machine...")
env = EnvScanner()
machine_data = env.scan_machine()
print(f"    Node: {machine_data['node']}")
print(f"    Python: {machine_data['python']}")
print(f"    Docker: {machine_data['docker']}")

print("\n[2] Scanning project...")
proj = ProjectScanner()
project_data = proj.scan_project(".")
print(f"    Type: {project_data['project_type']}")
print(f"    Python deps: {project_data['python_dependencies']}")

# Step 2: Build the prompt (show what gets sent to Ollama)
engine = DiagnosisEngine()
prompt = engine._build_prompt(machine_data, project_data)
print(f"\n[3] Prompt built for Ollama ({len(prompt)} chars)")
print(f"    First 200 chars: {prompt[:200]}...")

# Step 3: Try calling Ollama directly
print(f"\n[4] Calling Ollama model: {engine.model}")
print("    Waiting for response...")

start = time.time()
try:
    import ollama
    response = ollama.chat(
        model=engine.model,
        messages=[{'role': 'user', 'content': prompt}]
    )
    elapsed = round(time.time() - start, 2)
    
    raw = response['message']['content']
    print(f"\n[5] RAW Ollama response ({len(raw)} chars, took {elapsed}s):")
    print("-" * 40)
    print(raw[:1000])
    if len(raw) > 1000:
        print(f"... ({len(raw) - 1000} more chars)")
    print("-" * 40)
    
    # Step 4: Parse the response
    cleaned = raw.strip()
    if cleaned.startswith('```'):
        cleaned = cleaned.split('```')[1]
        if cleaned.startswith('json'):
            cleaned = cleaned[4:]
    
    # Try to find JSON in the response
    # Sometimes the model wraps it with thinking tags
    if '{' in cleaned:
        json_start = cleaned.index('{')
        # Find the matching closing brace
        depth = 0
        json_end = json_start
        for i in range(json_start, len(cleaned)):
            if cleaned[i] == '{':
                depth += 1
            elif cleaned[i] == '}':
                depth -= 1
                if depth == 0:
                    json_end = i + 1
                    break
        json_str = cleaned[json_start:json_end]
        parsed = json.loads(json_str)
        
        print(f"\n[6] PARSED JSON successfully!")
        print(f"    health_score: {parsed.get('health_score')}")
        print(f"    issues count: {len(parsed.get('issues', []))}")
        print(f"    summary: {parsed.get('summary', 'N/A')}")
        
        if parsed.get('issues'):
            print(f"\n    Issues from LLM:")
            for issue in parsed['issues']:
                print(f"      - [{issue.get('severity')}] {issue.get('title')}")
                print(f"        {issue.get('description', '')[:100]}")
        
        print(f"\n[RESULT] Ollama IS talking. Model={engine.model}, Response={elapsed}s")
        print(f"         LLM returned {len(parsed.get('issues', []))} issues, score={parsed.get('health_score')}")
    else:
        print(f"\n[WARNING] Response doesn't contain JSON. Raw content shown above.")
        
except Exception as e:
    elapsed = round(time.time() - start, 2)
    print(f"\n[ERROR] Ollama call failed after {elapsed}s: {type(e).__name__}: {e}")
    print(f"\n[7] Testing rules fallback instead...")
    fallback = engine._rules_fallback(machine_data, project_data)
    print(f"    Fallback health_score: {fallback['health_score']}")
    print(f"    Fallback issues: {len(fallback['issues'])}")
    print(f"\n[RESULT] Ollama is NOT available. Fallback rules engine works.")

print("\n" + "=" * 60)
