"""Diagnosis engine - uses local AI to explain issues."""

import json
import yaml
from pathlib import Path
import ollama


class DiagnosisEngine:
    """Uses local AI (Ollama) to diagnose and explain issues with rules fallback."""

    DEFAULT_MODEL = "qwen3:8b"

    def __init__(self, model=None):
        self.model = model or self.DEFAULT_MODEL

    def diagnose(self, machine_data, project_data, terminal_output=None):
        """Diagnose environment using Ollama AI or fallback rules.
        
        Args:
            machine_data: Output from scan_machine()
            project_data: Output from scan_project()
            terminal_output: List of dicts from run_health_checks() — real command output/errors
            
        Returns:
            Dict with issues, health_score, and summary
        """
        # Build the prompt for Ollama
        prompt = self._build_prompt(machine_data, project_data, terminal_output)
        
        # Try Ollama first
        try:
            response = ollama.chat(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}]
            )
            raw = response['message']['content']
            result = self._parse_llm_response(raw)
            return result
        except Exception as e:
            # Fall back to rules engine
            return self._rules_fallback(machine_data, project_data)

    def _build_prompt(self, machine_data, project_data, terminal_output=None):
        """Build the exact prompt string for Ollama.
        
        Includes real terminal command output so the LLM can diagnose
        from actual errors, not just version numbers.
        """
        # Build terminal output section
        terminal_section = ""
        if terminal_output:
            failed_checks = [c for c in terminal_output if not c.get("passed")]
            passed_checks = [c for c in terminal_output if c.get("passed")]
            
            terminal_section = "\n\nTerminal health check results (REAL command output from this machine):"
            
            if failed_checks:
                terminal_section += "\n\nFAILED CHECKS:"
                for check in failed_checks:
                    terminal_section += f"\n  Command: {check['command']}"
                    terminal_section += f"\n  Exit code: {check['exit_code']}"
                    if check.get('stdout'):
                        terminal_section += f"\n  stdout: {check['stdout']}"
                    if check.get('stderr'):
                        terminal_section += f"\n  stderr: {check['stderr']}"
                    terminal_section += "\n"
            
            if passed_checks:
                terminal_section += "\n\nPASSED CHECKS:"
                for check in passed_checks:
                    terminal_section += f"\n  {check['command']} -> OK"
                    if check.get('stdout'):
                        terminal_section += f" ({check['stdout'][:100]})"
        
        return f"""You are a senior DevOps engineer analyzing a developer environment.
Return ONLY a raw valid JSON object. Zero markdown. Zero explanation.
No backticks. Just the JSON object starting with {{ and ending with }}

Machine state:
{json.dumps(machine_data, indent=2)}

Project requirements:
{json.dumps(project_data, indent=2)}
{terminal_section}

Return this exact JSON structure:
{{
  "issues": [
    {{
      "id": "snake_case_unique_id",
      "severity": "critical",
      "title": "short clear title",
      "description": "explain exactly why this breaks this specific project",
      "fix_mac": "exact terminal command for macOS",
      "fix_linux": "exact terminal command for Linux",
      "fix_windows": "exact powershell command",
      "auto_fixable": true
    }}
  ],
  "health_score": 72,
  "summary": "one line summary of environment state"
}}

Severity rules:
- critical: will break the project right now
- warning: may cause issues or inconsistency
- info: best practice suggestion

Health score rules:
- Start at 100
- Subtract 25 per critical issue
- Subtract 10 per warning
- Subtract 3 per info
- Minimum 0"""

    def _parse_llm_response(self, raw):
        """Parse JSON from LLM response, handling markdown, thinking tags, etc."""
        raw = raw.strip()
        
        # Strip markdown code blocks
        if raw.startswith('```'):
            raw = raw.split('```')[1]
            if raw.startswith('json'):
                raw = raw[4:]
        
        # Find JSON object in response (handles thinking tags, extra text)
        if '{' in raw:
            start = raw.index('{')
            depth = 0
            end = start
            for i in range(start, len(raw)):
                if raw[i] == '{':
                    depth += 1
                elif raw[i] == '}':
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            return json.loads(raw[start:end])
        
        return json.loads(raw)

    def _rules_fallback(self, machine_data, project_data):
        """Fallback rules engine when Ollama is unavailable."""
        issues = []
        
        # Load rules from YAML
        rules_path = Path(__file__).parent / "rules.yaml"
        rules = []
        try:
            with open(rules_path, encoding="utf-8") as f:
                data = yaml.safe_load(f)
                rules = data.get("rules", [])
        except Exception:
            pass
        
        # Check node version mismatch
        installed_node = machine_data.get("node", "")
        required_node = project_data.get("required_node")
        if required_node and installed_node != "not_installed" and installed_node != required_node:
            rule = self._find_rule(rules, "node_mismatch")
            issues.append({
                "id": "node_mismatch",
                "severity": "critical",
                "title": rule.get("title", "Node version mismatch"),
                "description": f"Project requires Node {required_node}, but {installed_node} is installed. This will cause dependency installation failures.",
                "fix_mac": f"nvm install {required_node} && nvm use {required_node}",
                "fix_linux": f"nvm install {required_node} && nvm use {required_node}",
                "fix_windows": f"nvm install {required_node}; nvm use {required_node}",
                "auto_fixable": True
            })
        
        # Check python version mismatch
        installed_python = machine_data.get("python", "")
        required_python = project_data.get("required_python")
        if required_python and installed_python != "not_installed" and installed_python != required_python:
            rule = self._find_rule(rules, "python_mismatch")
            issues.append({
                "id": "python_mismatch",
                "severity": "critical",
                "title": rule.get("title", "Python version mismatch"),
                "description": f"Project requires Python {required_python}, but {installed_python} is installed. Package compatibility issues may occur.",
                "fix_mac": f"pyenv install {required_python} && pyenv local {required_python}",
                "fix_linux": f"pyenv install {required_python} && pyenv local {required_python}",
                "fix_windows": f"pyenv install {required_python}; pyenv local {required_python}",
                "auto_fixable": True
            })
        
        # Check missing env vars
        missing_vars = project_data.get("missing_env_vars", [])
        if missing_vars:
            rule = self._find_rule(rules, "missing_env_vars")
            issues.append({
                "id": "missing_env_vars",
                "severity": "critical",
                "title": rule.get("title", "Missing environment variables"),
                "description": f"Project requires {len(missing_vars)} environment variables from .env.example that are not set: {', '.join(missing_vars[:3])}{'...' if len(missing_vars) > 3 else ''}",
                "fix_mac": "cp .env.example .env && edit .env with your values",
                "fix_linux": "cp .env.example .env && nano .env",
                "fix_windows": "copy .env.example .env; notepad .env",
                "auto_fixable": True
            })
        
        # Check docker missing when project uses docker
        if project_data.get("has_docker") and machine_data.get("docker") == "not_installed":
            rule = self._find_rule(rules, "docker_missing")
            issues.append({
                "id": "docker_missing",
                "severity": "warning",
                "title": rule.get("title", "Docker not installed"),
                "description": "Project contains Dockerfile or docker-compose.yml but Docker is not installed on this machine.",
                "fix_mac": "brew install --cask docker",
                "fix_linux": "sudo apt-get install docker.io docker-compose",
                "fix_windows": "winget install Docker.DockerDesktop",
                "auto_fixable": False
            })
        
        # Calculate health score
        critical_count = sum(1 for i in issues if i["severity"] == "critical")
        warning_count = sum(1 for i in issues if i["severity"] == "warning")
        info_count = sum(1 for i in issues if i["severity"] == "info")
        
        health_score = max(0, 100 - (25 * critical_count) - (10 * warning_count) - (3 * info_count))
        
        # Build summary
        if health_score == 100:
            summary = "Environment is perfectly configured for this project"
        elif health_score >= 75:
            summary = "Environment is mostly compatible with minor issues"
        elif health_score >= 50:
            summary = "Environment has significant compatibility issues"
        else:
            summary = "Environment requires immediate attention to run this project"
        
        return {
            "issues": issues,
            "health_score": health_score,
            "summary": summary
        }

    def _find_rule(self, rules, rule_id):
        """Find a rule by ID."""
        for rule in rules:
            if rule.get("id") == rule_id:
                return rule
        return {}
