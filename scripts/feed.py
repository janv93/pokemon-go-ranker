import json
from datetime import datetime


def write_feed(output, data, updated_at):
    if output.exists():
        existing = json.loads(output.read_text())
        timestamp = existing.get("updatedAt")
        try:
            valid_timestamp = isinstance(timestamp, str) and datetime.fromisoformat(timestamp).tzinfo is not None
        except ValueError:
            valid_timestamp = False
        if valid_timestamp and {key: value for key, value in existing.items() if key != "updatedAt"} == data:
            print(f"No data changes in {output}")
            return False
    output.parent.mkdir(exist_ok=True)
    payload = {**data, "updatedAt": updated_at}
    output.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n")
    return True
