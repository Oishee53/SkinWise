# SkinWise

An AI skincare agent for Korean skincare products. Fixed safety rules come first; the AI only explains and sorts. It never gives a diagnosis. All safety rules and wording are a **draft** until a medical reviewer signs them.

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

Docs: [`docs/architecture/README.md`](docs/architecture/README.md)
