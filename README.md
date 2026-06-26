# AI Chess Benchmark

API-first software for benchmarking LLM chess play against deterministic agents.

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
uvicorn ai_chess_benchmark.main:app --reload
```

## Benchmarked Agents

Patricia can be installed as a calibrated UCI engine family from 500 to 2000 Elo
in 100 Elo steps:

```bash
python -m ai_chess_benchmark.agents.download patricia
```

After installation, agents such as `patricia_500`, `patricia_600`, and
`patricia_2000` appear in `GET /agents`.
