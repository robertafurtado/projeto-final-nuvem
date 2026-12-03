"""Teste real de API + PostgreSQL no ambiente Docker de CI."""
import json
import subprocess
import time
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8000"


def request(path, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=6) as response:
        body = response.read()
        return response.status, json.loads(body) if body else None


def wait_health():
    for _ in range(40):
        try:
            if request("/health") == (200, {"status": "ok", "database": "connected"}):
                return
        except OSError:
            pass
        time.sleep(2)
    raise RuntimeError("Health check indisponivel")


if __name__ == "__main__":
    wait_health()
    code, task = request("/api/tasks", "POST", {"title": "Persistencia CI"})
    assert code == 201
    task_id = task["id"]
    assert any(row["id"] == task_id for row in request("/api/tasks")[1])
    # Recria somente o container da aplicacao, preservando o PostgreSQL.
    subprocess.run(["docker", "compose", "up", "-d", "--no-deps", "--no-build", "--force-recreate", "app"], check=True)
    wait_health()
    assert any(row["id"] == task_id for row in request("/api/tasks")[1])
    assert request(f"/api/tasks/{task_id}", "PATCH", {"done": True})[1]["done"]
    assert request(f"/api/tasks/{task_id}", "DELETE")[0] == 204
    assert not any(row["id"] == task_id for row in request("/api/tasks")[1])
    print("CRUD e persistencia confirmados no PostgreSQL de CI")
