"""A refusal from a use case: plain words and what to do next. The API sends it as an error."""


class Refused(Exception):
    def __init__(self, status: int, code: str, message: str, next_action: str) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.message = message
        self.next_action = next_action


def not_found(what: str = "That item") -> Refused:
    return Refused(404, "not_found", f"{what} was not found.", "Go back and try again.")


def gate_closed() -> Refused:
    return Refused(
        403,
        "safety_check_required",
        "Please do the safety check first.",
        "Answer the safety questions again.",
    )
