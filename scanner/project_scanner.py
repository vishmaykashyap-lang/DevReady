"""Project scanner - analyzes project files."""

import os
import json
from pathlib import Path


class ProjectScanner:
    """Scans project files to understand requirements."""

    def scan_project(self, project_path="."):
        """Scan project with Rich spinner. Called by main.py with spinner."""
        path = Path(project_path).resolve()
        
        # Read version files
        required_node = self._read_nvmrc(path) or self._read_package_engines(path)
        required_python = self._read_python_version(path) or self._read_pyproject_python(path)
        
        # Read dependencies
        node_deps = self._read_package_json(path)
        python_deps = self._read_requirements_txt(path)
        
        # Detect framework from dependencies
        framework = self._detect_framework(node_deps)
        
        # Read env files
        env_example_vars = self._read_env_file(path, ".env.example")
        env_vars = self._read_env_file(path, ".env")
        missing_env_vars = [v for v in env_example_vars if v not in env_vars]
        
        # Detect project type
        has_package_json = (path / "package.json").exists()
        has_requirements = (path / "requirements.txt").exists() or (path / "pyproject.toml").exists()
        has_pom = (path / "pom.xml").exists()
        has_go_mod = (path / "go.mod").exists()
        has_docker = (path / "Dockerfile").exists() or (path / "docker-compose.yml").exists()
        
        if has_package_json and has_requirements:
            project_type = "fullstack"
        elif has_package_json:
            project_type = "nodejs"
        elif has_requirements:
            project_type = "python"
        elif has_pom:
            project_type = "java"
        elif has_go_mod:
            project_type = "go"
        else:
            project_type = "unknown"
        
        return {
            "path": str(path),
            "project_type": project_type,
            "framework": framework,
            "required_node": required_node,
            "required_python": required_python,
            "node_dependencies": node_deps,
            "python_dependencies": python_deps,
            "has_docker": has_docker,
            "env_example_vars": env_example_vars,
            "env_vars": env_vars,
            "missing_env_vars": missing_env_vars,
            "issues": []
        }

    def scan(self, project_path="."):
        """Full scan - alias for scan_project with issue detection."""
        findings = self.scan_project(project_path)
        findings["issues"] = self._detect_issues(findings)
        return findings

    def _read_nvmrc(self, path):
        """Read .nvmrc file."""
        try:
            nvmrc = path / ".nvmrc"
            if nvmrc.exists():
                content = nvmrc.read_text(encoding="utf-8")
                return content.strip().lstrip("v")
        except Exception:
            pass
        return None

    def _read_package_engines(self, path):
        """Read node version from package.json engines."""
        try:
            pkg = path / "package.json"
            if pkg.exists():
                data = json.loads(pkg.read_text(encoding="utf-8"))
                engines = data.get("engines", {})
                node_ver = engines.get("node", "")
                return node_ver.strip().lstrip("v") if node_ver else None
        except Exception:
            pass
        return None

    def _read_python_version(self, path):
        """Read .python-version file."""
        try:
            pv = path / ".python-version"
            if pv.exists():
                return pv.read_text(encoding="utf-8").strip()
        except Exception:
            pass
        return None

    def _read_pyproject_python(self, path):
        """Read python version from pyproject.toml."""
        try:
            pp = path / "pyproject.toml"
            if pp.exists():
                content = pp.read_text(encoding="utf-8")
                # Simple parsing - look for python-version or requires-python
                for line in content.split("\n"):
                    if "python" in line and ("=" in line or ">" in line):
                        return line.strip()
        except Exception:
            pass
        return None

    def _read_package_json(self, path):
        """Read and parse package.json dependencies."""
        try:
            pkg = path / "package.json"
            if pkg.exists():
                data = json.loads(pkg.read_text(encoding="utf-8"))
                deps = list(data.get("dependencies", {}).keys())
                dev_deps = list(data.get("devDependencies", {}).keys())
                return {"dependencies": deps, "devDependencies": dev_deps}
        except Exception:
            pass
        return None

    def _read_requirements_txt(self, path):
        """Read requirements.txt and strip version specifiers."""
        try:
            req = path / "requirements.txt"
            if req.exists():
                lines = req.read_text(encoding="utf-8").split("\n")
                packages = []
                for line in lines:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        # Strip version specifiers (>=, ==, <, etc)
                        for sep in [">=", "==", "<=", ">", "<", "~="]:
                            if sep in line:
                                line = line.split(sep)[0]
                                break
                        packages.append(line)
                return packages
        except Exception:
            pass
        return None

    def _detect_framework(self, node_deps):
        """Detect framework from Node dependencies."""
        if not node_deps or "dependencies" not in node_deps:
            return None
        
        deps = node_deps["dependencies"]
        framework_map = {
            "next": "Next.js",
            "react": "React",
            "vue": "Vue",
            "express": "Express",
            "@nestjs/core": "NestJS"
        }
        
        for dep, framework in framework_map.items():
            if dep in deps:
                return framework
        return None

    def _read_env_file(self, path, filename):
        """Read .env file and extract key names."""
        try:
            env_file = path / filename
            if env_file.exists():
                content = env_file.read_text(encoding="utf-8")
                keys = []
                for line in content.split("\n"):
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key = line.split("=")[0].strip()
                        keys.append(key)
                return keys
        except Exception:
            pass
        return []

    def _detect_issues(self, findings):
        """Detect project-level issues."""
        issues = []
        
        # Check for missing .env
        if findings["env_example_vars"] and findings["missing_env_vars"]:
            issues.append({
                "type": "missing_env",
                "severity": "warning",
                "message": f".env is missing {len(findings['missing_env_vars'])} variables from .env.example"
            })

        # Check for missing lockfile in node projects
        if findings["project_type"] == "nodejs":
            path = Path(findings["path"])
            has_lockfile = (
                (path / "package-lock.json").exists() or 
                (path / "yarn.lock").exists() or
                (path / "pnpm-lock.yaml").exists()
            )
            if not has_lockfile:
                issues.append({
                    "type": "no_lockfile",
                    "severity": "warning",
                    "message": "No lock file detected. Run: npm install to generate package-lock.json"
                })

        return issues
