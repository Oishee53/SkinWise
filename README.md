# SkinWise

An AI skincare agent for Korean skincare products. Fixed safety rules come first; the AI only explains and sorts. It never gives a diagnosis. All safety rules and wording are a **draft**: no medical professional has checked them.

## Run it (Windows, with Docker Desktop running)

1. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` (letters and digits only).
2. Start the app, then open <http://127.0.0.1:5173>:

```powershell
.\scripts\skinwise.ps1 up
```

| Command | Does |
|---|---|
| `.\scripts\skinwise.ps1 test` | Lint, types and all backend and screen tests |
| `.\scripts\skinwise.ps1 e2e` | Browser journeys on a throw-away stack |
| `.\scripts\skinwise.ps1 down` | Stops the app, keeps the data |

In Ubuntu/WSL the same targets work with `make`. By default the app uses sample products and a fake AI, so it needs no key.

For real shop products and the free AI, set these in `.env` (key from <https://console.groq.com>), then run `up` again:

```
PRODUCT_SOURCE=skinnora
LLM_PROVIDER=groq
GROQ_API_KEY=your key
```

The products load by themselves at the first start (about 12 minutes) and then once a day while the app runs. `docker compose logs reload` shows it. To load them by hand:

```powershell
docker compose exec api python -m app.seed
```

Test the agent with 30 fixed questions to the real AI. It prints a score:

```powershell
docker compose exec -T api python -u -m app.exam
```

Docs: [`docs/architecture/README.md`](docs/architecture/README.md)
