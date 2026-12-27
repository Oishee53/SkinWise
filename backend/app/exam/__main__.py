"""The agent's exam with the real AI: `python -m app.exam [1,5-7]`, or `make exam`."""

import logging
import sys

from app.config import load_settings
from app.exam.report import numbers_of, summary
from app.exam.run import run_exam
from app.main import create_app


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="    (%(message)s)", stream=sys.stdout)
    settings = load_settings()
    if settings.llm_provider == "fake":
        sys.exit("The exam needs a real AI: set LLM_PROVIDER and its key in .env.")
    try:
        numbers = numbers_of(sys.argv[1] if len(sys.argv) > 1 else "")
    except ValueError as error:
        sys.exit(str(error))
    done, not_asked = run_exam(create_app(settings), numbers)
    print(summary(done, not_asked), flush=True)


if __name__ == "__main__":
    main()
