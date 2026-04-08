"""Environment scanner - analyzes system environment."""

import os
import sys
import subprocess
import platform
import psutil
from pathlib import Path


class EnvScanner:
    """Scans the machine environment for dependencies and configurations."""

    def scan_machine(self):
        """Scan the machine with Rich spinner. Called by main.py with spinner."""
        return {
            "os": self._get_os_info(),
            "system": self._get_system_info(),
            "node": self._get_node_version(),
            "python": self._get_python_version(),
            "java": self._get_java_version(),
            "docker": self._get_docker_version(),
            "git": self._get_git_version(),
            "go": self._get_go_version(),
            "tools": self._get_tool_availability(),
            "issues": []
        }

    def scan(self):
        """Full scan - alias for scan_machine with issue detection."""
        findings = self.scan_machine()
        findings["issues"] = self._detect_issues(findings)
        return findings

    def _get_os_info(self):
        """Get OS information using platform module."""
        return {
            "system": platform.system(),
            "platform": sys.platform,
            "release": platform.release(),
            "machine": platform.machine(),
            "path_separator": os.sep,
            "shell": os.environ.get("SHELL", os.environ.get("COMSPEC", "unknown"))
        }

    def _get_system_info(self):
        """Get RAM and disk info using psutil."""
        try:
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            return {
                "ram_total_gb": round(mem.total / (1024**3), 2),
                "ram_available_gb": round(mem.available / (1024**3), 2),
                "disk_total_gb": round(disk.total / (1024**3), 2),
                "disk_free_gb": round(disk.free / (1024**3), 2)
            }
        except Exception:
            return {
                "ram_total_gb": "unknown",
                "ram_available_gb": "unknown",
                "disk_total_gb": "unknown",
                "disk_free_gb": "unknown"
            }

    def _get_node_version(self):
        """Get Node.js version - strip 'v' prefix."""
        try:
            result = subprocess.run(
                ["node", "--version"],
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return version.lstrip("v")  # Strip 'v' prefix
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        return "not_installed"

    def _get_python_version(self):
        """Get Python version - strip 'Python ' prefix."""
        try:
            result = subprocess.run(
                ["python", "--version"],
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip() or result.stderr.strip()
                return version.replace("Python ", "")  # Strip 'Python ' prefix
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # Try python3
        try:
            result = subprocess.run(
                ["python3", "--version"],
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip() or result.stderr.strip()
                return version.replace("Python ", "")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        return "not_installed"

    def _get_java_version(self):
        """Get Java version - parse from stderr (java prints to stderr)."""
        try:
            result = subprocess.run(
                ["java", "-version"],
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                timeout=5
            )
            # Java prints version to stderr
            output = result.stderr.strip() or result.stdout.strip()
            lines = output.split("\n")
            for line in lines:
                if "version" in line.lower():
                    # Extract version from quotes
                    if '"' in line:
                        version = line.split('"')[1]
                        return version
            return output[:50] if output else "version_unknown"
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        return "not_installed"

    def _get_docker_version(self):
        """Get Docker version - strip 'Docker version ' prefix."""
        try:
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return version.replace("Docker version ", "")  # Strip prefix
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        return "not_installed"

    def _get_git_version(self):
        """Get Git version - strip 'git version ' prefix."""
        try:
            result = subprocess.run(
                ["git", "--version"],
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return version.replace("git version ", "")  # Strip prefix
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        return "not_installed"

    def _get_go_version(self):
        """Get Go version - strip 'go version go' prefix."""
        try:
            result = subprocess.run(
                ["go", "version"],
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                # Format: "go version go1.21.0 windows/amd64"
                return version.replace("go version go", "").split()[0]  # Get just version
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        return "not_installed"

    def _get_tool_availability(self):
        """Quick check if tools are available."""
        tools = {}
        for tool in ["npm", "yarn", "pnpm", "pip", "conda", "make", "cargo", "mvn", "gradle"]:
            try:
                result = subprocess.run(
                    [tool, "--version"],
                    capture_output=True,
                    encoding='utf-8',
                    errors='replace',
                    timeout=2
                )
                tools[tool] = result.returncode == 0
            except (subprocess.TimeoutExpired, FileNotFoundError):
                tools[tool] = False
        return tools

    def _detect_issues(self, findings):
        """Detect environment issues."""
        issues = []
        
        # Check Python version (alert if < 3.8)
        py_version = findings.get("python", "")
        if py_version != "not_installed" and py_version != "unknown":
            try:
                parts = py_version.split(".")
                major = int(parts[0])
                minor = int(parts[1]) if len(parts) > 1 else 0
                if major < 3 or (major == 3 and minor < 8):
                    issues.append({
                        "type": "version",
                        "tool": "python",
                        "severity": "warning",
                        "message": f"Python {py_version} is outdated. Consider upgrading to 3.8+"
                    })
            except (ValueError, IndexError):
                pass

        # Check if Node is missing
        if findings.get("node") == "not_installed":
            issues.append({
                "type": "missing",
                "tool": "node",
                "severity": "info",
                "message": "Node.js not detected. May be needed for JS projects."
            })

        return issues

    def run_health_checks(self, project_path="."):
        """Run real terminal commands and capture output/errors.
        
        This is what gives the LLM real error data to diagnose from.
        Each check runs an actual command and captures stdout + stderr.
        """
        checks = []
        path = Path(project_path).resolve()

        # 1. pip check — finds broken dependencies
        checks.append(self._run_cmd(
            "pip_check",
            "Check Python package compatibility",
            ["pip", "check"]
        ))

        # 2. git status — shows uncommitted changes, detached HEAD, etc.
        checks.append(self._run_cmd(
            "git_status",
            "Check git repository state",
            ["git", "status", "--short"],
            cwd=str(path)
        ))

        # 3. git config — check if user is configured
        checks.append(self._run_cmd(
            "git_config_user",
            "Check git user configuration",
            ["git", "config", "user.name"],
            cwd=str(path)
        ))

        # 4. Try importing project dependencies (Python projects)
        req_file = path / "requirements.txt"
        if req_file.exists():
            try:
                lines = req_file.read_text(encoding="utf-8").splitlines()
                packages = []
                for line in lines:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        pkg = line.split(">=")[0].split("==")[0].split("<")[0].split(">")[0].split("~=")[0].strip()
                        # Convert package name to importable format
                        import_name = pkg.replace("-", "_").lower()
                        packages.append(import_name)
                
                if packages:
                    # Build a command that tries to import each package
                    import_test = "; ".join(
                        [f"import {p}" for p in packages[:10]]  # Limit to 10
                    )
                    checks.append(self._run_cmd(
                        "python_imports",
                        "Test importing project dependencies",
                        ["python", "-c", import_test]
                    ))
            except Exception:
                pass

        # 5. npm ls — check for missing/broken node modules
        pkg_json = path / "package.json"
        if pkg_json.exists():
            checks.append(self._run_cmd(
                "npm_ls",
                "Check Node.js dependency tree",
                ["npm", "ls", "--depth=0"],
                cwd=str(path)
            ))

        # 6. Docker status — is Docker daemon running?
        checks.append(self._run_cmd(
            "docker_info",
            "Check Docker daemon status",
            ["docker", "info", "--format", "{{.ServerVersion}}"]
        ))

        # 7. Disk space warning check
        checks.append(self._run_cmd(
            "disk_space",
            "Check available disk space",
            ["python", "-c",
             "import psutil; d=psutil.disk_usage('/'); "
             "print(f'Free: {d.free/1024**3:.1f}GB / {d.total/1024**3:.1f}GB ({d.percent}% used)'); "
             "exit(1 if d.percent > 90 else 0)"]
        ))

        # 8. Port 7337 availability (for our server)
        checks.append(self._run_cmd(
            "port_check",
            "Check if DevReady server port is available",
            ["python", "-c",
             "import socket; s=socket.socket(); s.settimeout(1); "
             "r=s.connect_ex(('localhost',7337)); s.close(); "
             "print('Port 7337: IN USE' if r==0 else 'Port 7337: AVAILABLE'); "
             "exit(0)"]
        ))

        return checks

    def _run_cmd(self, check_id, description, cmd, cwd=None):
        """Run a single command and capture its full output.
        
        Returns a dict with the command, exit code, stdout, stderr.
        This is the raw terminal data that gets fed to the LLM.
        """
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                encoding='utf-8',
                errors='replace',
                timeout=15,
                cwd=cwd
            )
            return {
                "id": check_id,
                "description": description,
                "command": " ".join(cmd) if isinstance(cmd, list) else cmd,
                "exit_code": result.returncode,
                "stdout": result.stdout.strip()[:500],  # Cap at 500 chars
                "stderr": result.stderr.strip()[:500],
                "passed": result.returncode == 0
            }
        except FileNotFoundError:
            return {
                "id": check_id,
                "description": description,
                "command": " ".join(cmd) if isinstance(cmd, list) else cmd,
                "exit_code": -1,
                "stdout": "",
                "stderr": "Command not found",
                "passed": False
            }
        except subprocess.TimeoutExpired:
            return {
                "id": check_id,
                "description": description,
                "command": " ".join(cmd) if isinstance(cmd, list) else cmd,
                "exit_code": -2,
                "stdout": "",
                "stderr": "Command timed out after 15 seconds",
                "passed": False
            }
        except Exception as e:
            return {
                "id": check_id,
                "description": description,
                "command": " ".join(cmd) if isinstance(cmd, list) else cmd,
                "exit_code": -3,
                "stdout": "",
                "stderr": str(e)[:500],
                "passed": False
            }
