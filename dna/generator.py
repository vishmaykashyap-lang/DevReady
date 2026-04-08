"""DNA generator - creates environment fingerprints."""

import hashlib
import json
import os
from datetime import date
from pathlib import Path


class DNAGenerator:
    """Generates environment DNA/fingerprints."""

    def generate_dna(self, machine_data, project_data):
        """Generate DNA for current environment.
        
        Args:
            machine_data: Output from scan_machine()
            project_data: Output from scan_project()
            
        Returns:
            Dict with DNA payload including dna_hash
        """
        # STEP 1 - Read lock file contents for dep_hash
        dep_hash = self._calculate_dep_hash(project_data)
        
        # STEP 2 - Build payload dict
        payload = {
            "devready_version": "1.0",
            "created": str(date.today()),
            "created_by": os.getlogin(),
            "stack": {
                "node": machine_data.get("node", "not_installed"),
                "python": machine_data.get("python", "not_installed"),
                "docker": machine_data.get("docker", "not_installed")
            },
            "required_env_vars": project_data.get("env_example_vars", []),
            "project_type": project_data.get("project_type", "unknown"),
            "framework": project_data.get("framework", "unknown"),
            "dep_hash": dep_hash
        }
        
        # STEP 3 - Generate dna_hash
        data_string = json.dumps(payload, sort_keys=True)
        dna_hash = hashlib.sha256(data_string.encode()).hexdigest()
        payload["dna_hash"] = dna_hash
        
        return payload

    def _calculate_dep_hash(self, project_data):
        """Calculate SHA-256 hash of dependency lock files."""
        path = Path(project_data.get("path", "."))
        combined = ""
        
        # Try reading package-lock.json
        try:
            lock_file = path / "package-lock.json"
            if lock_file.exists():
                combined += lock_file.read_text(encoding="utf-8")
        except Exception:
            pass
        
        # Try reading yarn.lock
        try:
            yarn_lock = path / "yarn.lock"
            if yarn_lock.exists():
                combined += yarn_lock.read_text(encoding="utf-8")
        except Exception:
            pass
        
        # Try reading requirements.txt
        try:
            req_file = path / "requirements.txt"
            if req_file.exists():
                combined += req_file.read_text(encoding="utf-8")
        except Exception:
            pass
        
        # Hash the combined content
        if combined:
            return hashlib.sha256(combined.encode()).hexdigest()[:16]
        return "no_lock_files"

    def save(self, dna, path=".devready/dna.json"):
        """Save DNA to file."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dna, f, indent=2)
        return path

    def generate(self, env_scan, project_scan):
        """Legacy generate method - calls generate_dna."""
        return self.generate_dna(env_scan, project_scan)
