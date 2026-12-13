# -*- coding: utf-8 -*-
"""Проверка синтаксиса test-скриптов коллекции Postman через node --check."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

collection = json.loads(Path("postman/MilkFactory.postman_collection.json").read_text(encoding="utf-8"))
tmp = Path(tempfile.mkdtemp())
errors = 0
for folder in collection["item"]:
    for request in folder["item"]:
        for event in request.get("event", []):
            if event["listen"] != "test":
                continue
            code = "\n".join(event["script"]["exec"])
            f = tmp / (request["name"].replace("/", "_").replace(" ", "_").replace("{", "").replace("}", "") + ".js")
            f.write_text(code, encoding="utf-8")
            result = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
            status = "OK" if result.returncode == 0 else "ОШИБКА"
            print(f"{status:8} {request['name']}")
            if result.returncode != 0:
                errors += 1
                print(result.stderr)
print(f"\nВсего скриптов с ошибками: {errors}")
sys.exit(1 if errors else 0)
