"""API e interface web da lista de tarefas."""

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, StringConstraints
from typing import Annotated

from app import db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app):
    # O banco deve existir; a tabela e criada automaticamente, sem apagar dados.
    for attempt in range(12):
        try:
            await asyncio.to_thread(db.initialize)
            break
        except Exception as exc:
            logger.warning("Banco indisponivel (%s), tentativa %s/12", type(exc).__name__, attempt + 1)
            if attempt == 11:
                raise RuntimeError("Nao foi possivel inicializar o banco") from None
            await asyncio.sleep(3)
    yield


app = FastAPI(title="Projeto Final - Nuvem", version="1.0", lifespan=lifespan)


class TaskCreate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class TaskUpdate(BaseModel):
    done: bool


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/health")
def health():
    try:
        db.ping()
    except Exception:
        return JSONResponse(status_code=503, content={"status": "error", "database": "unavailable"})
    return {"status": "ok", "database": "connected"}


@app.get("/api/tasks")
def list_tasks():
    return db.list_tasks()


@app.post("/api/tasks", status_code=201)
def create_task(task: TaskCreate):
    return db.create_task(task.title)


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: int, task: TaskUpdate):
    result = db.update_task(task_id, task.done)
    if result is None:
        raise HTTPException(status_code=404, detail="Tarefa nao encontrada")
    return result


@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    if db.delete_task(task_id) is None:
        raise HTTPException(status_code=404, detail="Tarefa nao encontrada")
    return Response(status_code=204)
