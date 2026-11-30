import re
from dataclasses import dataclass

from .normalization import Unsupported, tokens


@dataclass(frozen=True)
class Command:
    intent: str
    job: int | None = None
    produced: int | None = None
    rejected: int | None = None
    dispatch: bool = False
    invoice: bool = False
    today: bool = False
    message: str = ""
    previous_rejected: int | None = None
    number: int | None = None
    same_job: bool = False
    options_specified: bool = False
    problem: str = ""
    recover: str = ""
    exclusive: bool = False


CONTROLS = {
    "confirm": {
        "confirm",
        "yes confirm",
        "yes confirm do",
        "yes confirm do do",
        "confirm do",
        "confirm do do",
        "confirm it",
        "confirm workflow",
        "yes confirm workflow",
        "confirm the workflow",
    },
    "cancel": {
        "cancel",
        "cancel do",
        "cancel do do",
        "cancel it",
        "cancel workflow",
        "cancel the workflow",
        "cancel last command",
        "cancel the last command",
        "last command cancel do",
        "last command cancel do do",
        "last workflow cancel do",
    },
    "undo": {
        "undo",
        "undo last workflow",
        "undo the last workflow",
        "undo last command",
        "last workflow undo do",
    },
}
JOB = re.compile(
    r"(?<!\S)(?:(?:job|(?:work )?order)(?: number)?(?: \|)?"
    r"|जब number(?: \|)?|जब(?= \d+(?: ke| ka| ki| mein| \||$))) (\d+)(?!\S)"
)
LABEL = r"ready|produced|reject|accepted"
QUALIFIER = r"unit|is|was|done|of|been|has|have|got|count"
QUANTITY = re.compile(
    rf"\b(?:(?P<before>\d+)(?: (?:{QUALIFIER})){{0,4}} (?P<post>{LABEL})"
    rf"|(?P<pre>{LABEL})(?: (?:{QUALIFIER})){{0,4}} (?P<after>\d+)(?: unit)?)\b"
)
UNCLEAR_QUANTITY = re.compile(
    r"(?<!\S)(?:(?P<produced>(?:racket )?produced(?: of)? a d unit"
    r"|(?:a d|ए द) unit (?:ready|produced))"
    r"|(?P<rejected>reject(?: was| is)? fife unit|fife unit reject))(?!\S)"
)
GRAMMAR = set(
    "ke ka ki se mein ofthese for is was and also do ko to the a an of in on from "
    "unit please with them those these same remaining rest batch all have has been that which "
    "newly done get it this out count but we mark |".split()
)
DOMAIN = {
    "job",
    "work",
    "order",
    "number",
    "ready",
    "produced",
    "reject",
    "accepted",
    "dispatch",
    "reserve",
    "invoice",
    "draft",
    "prepare",
    "make",
    "record",
    "only",
}
QUERY_WORDS = {
    "check",
    "status",
    "tell",
    "show",
    "how",
    "what",
    "whats",
    "hows",
    "available",
    "total",
    "last",
}
OPERATIONS = {"make", "prepare", "record", "reserve"}
QUANTITY_FIELD = {
    "ready": "produced",
    "produced": "produced",
    "reject": "rejected",
    "accepted": "accepted",
}
DISPATCH_ACTION = re.compile(
    r"\b(?:prepare|reserve)(?: (?:the|accepted|unit|stock|for)){0,5} dispatch\b"
    r"|\bdispatch(?: (?:ke|for|ready|accepted|unit|make|reserve|prepare)){0,7} do\b"
    r"|\bget(?: (?:the|accepted|unit)){1,4} ready for dispatch\b"
)
INVOICE_ACTION = re.compile(
    r"\b(?:make|prepare)(?: (?:a|an|the|new|draft)){0,4} invoice(?: draft)?\b"
    r"|\binvoice draft(?: also)? (?:make|do)\b"
    r"|\bdraft(?: (?:a|an|the))? invoice\b"
)
JOINT_ACTION = re.compile(r"\bdispatch and (?:the )?invoice draft (?:make|do)\b")
CHOICES = {
    "both": (True, True),
    "yes both": (True, True),
    "both make": (True, True),
    "both do": (True, True),
    "both make do": (True, True),
    "yes both make": (True, True),
    "yes both make do": (True, True),
    "yes both do": (True, True),
    "yes do both": (True, True),
    "do both": (True, True),
    "production only": (False, False),
    "produced only": (False, False),
    "only produced": (False, False),
    "only produced record": (False, False),
    "only produced record do": (False, False),
    "only record produced": (False, False),
    "dispatch only": (True, False),
    "only dispatch": (True, False),
    "only dispatch do": (True, False),
    "reserve dispatch": (True, False),
    "prepare dispatch": (True, False),
    "prepare dispatch only": (True, False),
    "only prepare dispatch": (True, False),
    "invoice draft only": (False, True),
    "only invoice draft": (False, True),
    "only invoice draft make": (False, True),
    "only invoice draft make do": (False, True),
    "only make an invoice draft": (False, True),
    "draft an invoice only": (False, True),
    "invoice draft make": (False, True),
    "invoice draft make do": (False, True),
    "draft an invoice": (False, True),
}
EXCLUSIVE_SCOPE = re.compile(
    r"(?<!\S)(?:"
    + "|".join(
        re.escape(form)
        for form in sorted(CHOICES, key=len, reverse=True)
        if "only" in form.split()
    )
    + r")(?!\S)"
)


def clarify(message, problem="unsupported"):
    return Command("clarification", message=message, problem=problem)


def _query(words, job):
    terms = set(words)
    if not terms & QUERY_WORDS:
        return None
    if (
        terms
        & {
            "confirm",
            "cancel",
            "undo",
            "not",
        }
        or terms & OPERATIONS
    ):
        return None
    if "stock" in terms:
        intent = "query_stock"
    elif "invoice" in terms:
        intent = "query_invoice"
    elif "reject" in terms:
        intent = "query_rejected"
    elif "produced" in terms or "ready" in terms:
        intent = "query_produced"
    elif "last" in terms and terms & {"workflow", "command"}:
        intent = "query_last"
    elif "status" in terms or terms & {"job", "order"}:
        intent = "query_job"
    else:
        return None
    return Command(intent, job=job, today="today" in terms)


def _extract_quantities(phrase):
    quantities = {}
    for match in QUANTITY.finditer(phrase):
        label = match["pre"] or match["post"]
        slot = QUANTITY_FIELD[label]
        if slot in quantities:
            return {}, clarify(
                f"I heard two {slot} quantities. Please give one value.",
                "ambiguous_quantity",
            )
        quantities[slot] = int(match["before"] or match["after"])
    return quantities, None


def _optional_actions(phrase):
    clauses = re.split(r" (?:\||and) ", phrase)
    return (
        any(DISPATCH_ACTION.search(clause) for clause in clauses)
        or bool(JOINT_ACTION.search(phrase)),
        any(INVOICE_ACTION.search(clause) for clause in clauses),
    )


def _targets_rejected_goods(phrase):
    # Preserve clause boundaries while checking what an action applies to.
    # Extracting "2 rejected" as a count first would erase the target in
    # "dispatch only for 2 rejected pieces".
    action = r"\b(?:dispatch|reserve|invoice|draft)\b"
    for clause in re.split(r"\s*(?:\||\band\b)\s*", phrase):
        if "reject" not in clause.split():
            continue
        if re.search(
            r"\bfor (?:the |those |these )?(?:\d+ (?:unit )?)?reject\b", clause
        ):
            return True
        if re.search(action + r".*\breject\b|\breject unit\b.*" + action, clause):
            return True
    return False


def _record(phrase, job, terms):
    exclusive = None
    if "only" in terms:
        match = EXCLUSIVE_SCOPE.search(phrase)
        if not match or set(
            (phrase[: match.start()] + " " + phrase[match.end() :]).split()
        ) & {"only", "invoice", "dispatch", "reserve", "draft"}:
            return clarify(
                "Which actions should I include: dispatch, invoice draft, or production only?",
                "options",
            )
        exclusive = CHOICES[match[0]]
    unclear = list(UNCLEAR_QUANTITY.finditer(phrase)) if job is not None else []
    if len(unclear) > 1:
        return clarify("Please repeat both exact quantities.", "ambiguous_quantity")
    recover = unclear[0].lastgroup if unclear else ""
    if recover:
        phrase = UNCLEAR_QUANTITY.sub(" | ", phrase)
        # The recorded ASR recovery case coordinates “prepared dispatch” with
        # a second, explicit directive. Never turn a subject's past activity
        # (“we prepared dispatch”) into a fresh reservation.
        phrase = re.sub(
            r"(?<= reject )prepared dispatch(?= and make (?:an? )?invoice draft\b)",
            "prepare dispatch",
            phrase,
        )
        terms = set(phrase.split())
    if terms & {"prepared", "reserved", "रिजर्व्ड", "आरक्षित"}:
        return clarify(
            "That sounds like a report of earlier work. Restate the job, counts and which actions you want to take now.",
            "action_scope",
        )
    quantities, problem = _extract_quantities(phrase)
    if problem:
        return problem
    if recover in quantities or (recover and "accepted" in quantities):
        return clarify(
            "I heard more than one possible quantity. Please repeat the counts.",
            "ambiguous_quantity",
        )
    remainder = QUANTITY.sub(" ", phrase).split()
    # A label left over after extracting the counts can describe the goods
    # to dispatch or bill. Only accepted goods are eligible for either action.
    if terms & {"dispatch", "reserve", "invoice", "draft"} and (
        "reject" in remainder or _targets_rejected_goods(phrase)
    ):
        return clarify(
            "Only accepted pieces can be reserved or invoiced. Restate the job, counts and actions for the accepted pieces.",
            "ineligible_goods",
        )
    if any(word.isdecimal() for word in remainder):
        if job is None and terms & {"job", "order", "जब", "number"}:
            return clarify(
                "Which job number should I use? Say the number after 'job'.",
                "job_number",
            )
        return clarify(
            "I heard an extra number without a clear label. Which number is the produced or rejected quantity?",
            "ambiguous_quantity",
        )
    if set(remainder) - GRAMMAR - DOMAIN:
        if job is None and terms & {"job", "order", "जब", "number"}:
            return clarify(
                "I could not understand the job number. Please repeat it.", "job_number"
            )
        if (
            job is not None
            and "produced" not in quantities
            and terms & {"produced", "ready"}
        ):
            return clarify(
                f"I heard Job {job}, but the produced quantity was unclear. Repeat the complete instruction with an exact quantity.",
                "produced_quantity",
            )
        return clarify(
            "I could not verify part of that instruction. Repeat the action or say a quantity followed by 'ready' or 'rejected'.",
            "unsupported",
        )
    if not quantities and job is None:
        return clarify(
            "Which job should I use? Say its number and the quantities you have.",
            "job_number",
        )
    dispatch, invoice = (
        exclusive if exclusive is not None else _optional_actions(phrase)
    )
    if "invoice" in terms and ("draft" not in terms or not invoice):
        return clarify(
            "Should I create an invoice draft for this job?", "invoice_draft"
        )
    if "dispatch" in terms and not dispatch:
        return clarify(
            "Should I prepare a dispatch reservation for the accepted pieces?",
            "dispatch",
        )
    accepted = quantities.pop("accepted", None)
    if accepted is not None:
        if not {"produced", "rejected"} <= quantities.keys():
            return clarify(
                "How many pieces were produced and how many were rejected?",
                "accepted_quantity",
            )
        if accepted != quantities["produced"] - quantities["rejected"]:
            return clarify(
                "The accepted quantity does not match the produced and rejected counts. Please repeat the counts.",
                "ambiguous_quantity",
            )
    return Command(
        "clarification" if recover else "record",
        job=job,
        dispatch=dispatch,
        invoice=invoice,
        same_job="same" in terms and bool(terms & {"job", "order"}),
        options_specified=exclusive is not None or dispatch or invoice,
        exclusive=exclusive is not None,
        message=f"I heard Job {job}, but the {recover} quantity was unclear."
        if recover
        else "",
        recover=recover,
        **quantities,
    )


def _parse(words):
    if words and words[0] in {"hello", "hi", "हेलो", "नमस्ते"}:
        words = words[1:]
    phrase = " ".join(words)
    plain = " ".join(w for w in words if w != "|")
    if not plain:
        return clarify(
            "I didn't hear any words. Please try the microphone again or enter the transcript.",
            "empty",
        )
    number = re.fullmatch(r"(?:(?:sorry )?(?:i meant|it was) )?(\d+)( unit)?", plain)
    if number:
        return Command("quantity" if number[2] else "number", number=int(number[1]))
    control = plain.removeprefix("please ").removesuffix(" please")
    if control in {"help", "show commands", "what can i say", "मदद", "command tell"}:
        return Command("help")
    register = r"(?:(?:my|our|the|all|मेरे|हमारे|सारे|सभी|mere|hamare) )?(?:(?:work )?orders?|jobs?)"
    if re.fullmatch(rf"(?:show (?:me )?{register}|{register} show)", control):
        return Command("query_orders")
    lookup = re.fullmatch(
        r"(?:open (?:the )?(?:(?:work )?order|job)(?: number)? (\d+)|"
        r"(?:(?:work )?order|job)(?: number)? (\d+) (?:खोलो|खोलिए|kholo))",
        control,
    )
    if lookup:
        return Command("query_job", job=int(lookup[1] or lookup[2]))
    if control in {"record produced", "produced record do"}:
        return Command("record")
    for intent, forms in CONTROLS.items():
        if control in forms:
            return Command(intent)
    if control in CHOICES:
        dispatch, invoice = CHOICES[control]
        return Command(
            "options",
            dispatch=dispatch,
            invoice=invoice,
            options_specified=True,
            exclusive="only" in control.split(),
        )
    # "जब 104 रेडी है" is both a reported ASR fragment and an incomplete clause.
    # In this narrow form it can open a question, but supplies no business quantity.
    fragment = re.fullmatch(
        r"जब (\d+) (?:ready|produced)(?: (?:is|was|done)){0,3}", plain
    )
    if fragment:
        return Command("record", job=int(fragment[1]))
    job_ids = {int(match[1]) for match in JOB.finditer(phrase)}
    job = next(iter(job_ids), None)
    remainder = JOB.sub(" ", phrase)
    terms = set(remainder.split())
    correction = (
        re.fullmatch(
            r"(?:reject )?(\d+) nahi (\d+)(?: unit)?(?: reject)?(?: was)?(?: is)?",
            plain,
        )
        if "reject" in terms
        else None
    )
    if correction:
        return Command(
            "correct", rejected=int(correction[2]), previous_rejected=int(correction[1])
        )
    if terms & {"not", "nahi"}:
        return clarify(
            "Restate the job and counts. Say 'production only', 'dispatch only', 'invoice draft only', or 'prepare dispatch and draft an invoice'.",
            "negation",
        )
    if "if" in terms:
        return clarify(
            "That instruction sounds conditional. When you are ready, state the job, counts and actions to include.",
            "negation",
        )
    if len(job_ids) > 1 or "or" in words:
        return clarify(
            "Please give one work order and one quantity for each action.",
            "ambiguous_quantity",
        )
    correction = re.fullmatch(
        r"(?:change|correct|update)(?: the)? reject(?: unit| count)? to (\d+)(?: unit)?",
        plain,
    ) or re.fullmatch(r"reject(?: ki)? count (\d+)(?: unit)? do(?: do)?", plain)
    if correction:
        return Command("correct", rejected=int(correction[1]))
    correction = re.fullmatch(
        r"(?:change|correct|update)(?: the)? produced(?: unit| count)? to (\d+)(?: unit)?",
        plain,
    ) or re.fullmatch(r"produced(?: ki| ka)? count (\d+)(?: unit)? do(?: do)?", plain)
    if correction:
        return Command("correct", produced=int(correction[1]))
    if plain in {
        "invoice draft also make do",
        "invoice draft also make",
        "also draft an invoice",
        "add an invoice draft",
        "add invoice draft",
    }:
        return Command("correct", invoice=True)
    if terms & {"confirm", "cancel", "undo", "जब", "about"}:
        if job is None and terms & {"job", "order", "number"} and "जब" in terms:
            return clarify(
                "I could not understand the job number. Please repeat it.", "job_number"
            )
        if "about" in terms:
            return clarify(
                "Please repeat the exact quantity before I prepare the plan.",
                "ambiguous_quantity",
            )
        return clarify(
            "Please say one explicit instruction. To confirm a reviewed plan, say 'Yes, confirm'.",
            "control",
        )

    # A query must be classified before mutation terms can populate a plan.
    query = _query(words, job)
    if query:
        if (
            QUANTITY.search(remainder)
            or any(word.isdecimal() for word in terms)
            or {"stock", "invoice"} <= terms
            or (
                "reject" in terms
                and bool(terms & {"produced", "ready"})
                and "stock" not in terms
            )
        ):
            return clarify(
                "Please give either a read-only question or a production instruction, one at a time.",
                "mixed_intent",
            )
        return query
    return _record(remainder, job, terms)


def parse_command(transcript: str) -> Command:
    if not isinstance(transcript, str) or len(transcript) > 2000:
        return clarify(
            "Please send a short text transcript, up to 2,000 characters.", "length"
        )
    try:
        command = _parse(tokens(transcript))
    except Unsupported as exc:
        return clarify(str(exc), "number_format")
    if re.search(r"[?？]", transcript) and command.intent in {
        "confirm",
        "cancel",
        "undo",
        "correct",
        "options",
        "record",
        "number",
        "quantity",
    }:
        # "Can you log ...?" is a supported polite request. A question mark
        # elsewhere on an action can instead be uncertainty about its scope.
        question = re.split(r"[?？]", transcript)
        if (
            command.intent == "record"
            and len(question) == 2
            and re.fullmatch(r"\s*can\s+you\s+log\b[^.!;।]*", question[0], re.I)
            and not set(tokens(question[0]))
            & {"dispatch", "invoice", "reserve", "draft"}
        ):
            return command
        if command.intent in {"number", "quantity"}:
            return clarify("Please give the exact quantity.", "ambiguous_quantity")
        return clarify(
            "Please state the action or decision explicitly before it is included in a plan.",
            "action_scope"
            if command.intent in {"record", "options", "correct"}
            else "control",
        )
    return command
