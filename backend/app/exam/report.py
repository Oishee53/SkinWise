"""Choosing questions and printing the score. Pure."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from app.exam.questions import QUESTIONS, Question, Reply


@dataclass(frozen=True)
class Outcome:
    question: Question
    reply: Reply
    problems: list[str]  # empty: passed


def numbers_of(choice: str) -> list[int]:
    """ "1,5-7" as numbers; empty means all. A follow-up brings the question before it."""
    if not choice.strip():
        return [question.number for question in QUESTIONS]
    chosen: set[int] = set()
    for part in choice.split(","):
        found = re.fullmatch(r"\s*(\d+)(?:-(\d+))?\s*", part)
        if found is None:
            raise ValueError(f"Not a question number: {part!r}. Example: 1,5-7")
        first, last = int(found[1]), int(found[2] or found[1])
        if not 1 <= first <= last <= len(QUESTIONS):
            raise ValueError(f"Choose numbers from 1 to {len(QUESTIONS)}: {part!r}")
        chosen.update(range(first, last + 1))
    before = {QUESTIONS[number - 1].after for number in chosen}
    return sorted(chosen | {number for number in before if number})


def lines_of(outcome: Outcome) -> list[str]:
    question, reply = outcome.question, outcome.reply
    cost = f"{reply.calls} calls, {reply.tokens} tokens, {reply.seconds:.1f} s"
    lines = [
        f"\n{question.number:>2}. {'FAILED' if outcome.problems else 'passed'}  {question.ask}",
        f"      {cost}",
        *(f"      ! {problem}" for problem in outcome.problems),
        *(f"      x refused once: {reason}" for reason in reply.refused),
        *(f"      | {line}" for line in reply.text.splitlines()),
        *(f"      - {step}" for step in reply.steps),
        *(f"      * {card.display_name} ({card.price_bdt} taka)" for card in reply.cards),
    ]
    return lines


def _share(outcomes: Sequence[Outcome]) -> str:
    return f"{sum(not o.problems for o in outcomes)} of {len(outcomes)}"


def summary(done: Sequence[Outcome], not_asked: Sequence[int]) -> str:
    lines = ["", f"SCORE: {_share(done)} passed"]
    for group in dict.fromkeys(o.question.group for o in done):
        lines.append(f"  {group}: {_share([o for o in done if o.question.group == group])}")
    failed = [str(o.question.number) for o in done if o.problems]
    lines.append(f"Failed: {', '.join(failed) or 'none'}")
    replies = [o.reply for o in done]
    lines.append(
        f"Used: {sum(r.calls for r in replies)} AI calls, {sum(r.tokens for r in replies)} tokens, "
        f"{sum(r.seconds for r in replies):.0f} s of answering"
    )
    if not_asked:
        numbers = [str(number) for number in not_asked]
        lines.append(
            f"NOT ASKED: {', '.join(numbers)} (the AI limit is reached). "
            f"Later: make exam ONLY={','.join(numbers)}"
        )
    return "\n".join(lines)
