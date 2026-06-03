import json
import os
from datetime import datetime

def log_result(data, filename="data/outputs/results.json"):
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    if os.path.exists(filename):
        with open(filename, "r") as f:
            existing = json.load(f)
    else:
        existing = []

    existing.append({
        "time": datetime.now().isoformat(),
        **data
    })

    with open(filename, "w") as f:
        json.dump(existing, f, indent=2)