from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ai_chess_benchmark.api.agent_routes import router as agent_router
from ai_chess_benchmark.api.game_routes import router as game_router
from ai_chess_benchmark.api.harness_routes import router as harness_router
from ai_chess_benchmark.api.match_routes import router as match_router

STATIC_DIR = Path(__file__).parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Chess Benchmark",
        description="Benchmark LLM chess play against deterministic agents.",
        version="0.1.0",
    )
    app.include_router(game_router)
    app.include_router(agent_router)
    app.include_router(harness_router)
    app.include_router(match_router)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
