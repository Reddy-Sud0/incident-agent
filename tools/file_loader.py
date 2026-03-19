import json
import csv
import os

def load_file(path: str, file_type: str = "auto") -> dict | list | str:
    """
    Load and parse input files.
    file_type: "json", "csv", "text", "auto"
    Returns parsed object or raw string.
    Security: validate path is within allowed directories,
    reject any path with ".." or absolute paths outside project.
    """
    if ".." in path or path.startswith("/"):
        return ""
    
    # Simple path validation (assuming run from project root)
    allowed_dirs = ["logs", ".", "gold", "output"]
    dirname = os.path.dirname(path)
    if dirname and dirname not in allowed_dirs:
        # allow nested paths like ./logs etc if they don't escape
        if not path.startswith(tuple(d + "/" for d in allowed_dirs)) and not path.startswith("./"):
            return ""

    if not os.path.exists(path):
        return ""

    if file_type == "auto":
        if path.endswith(".json"):
            file_type = "json"
        elif path.endswith(".csv"):
            file_type = "csv"
        else:
            file_type = "text"

    try:
        with open(path, "r", encoding="utf-8") as f:
            if file_type == "json":
                return json.load(f)
            elif file_type == "csv":
                reader = csv.DictReader(f)
                return [row for row in reader]
            else:
                return f.read()
    except Exception:
        return ""
