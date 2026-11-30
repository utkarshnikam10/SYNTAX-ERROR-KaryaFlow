"""Collect an order using explicit, scoped answers. This module never posts an order."""

import re
import unicodedata
from decimal import Decimal

from .normalization import Unsupported, tokens


def clean(text):
    return (
        " ".join(unicodedata.normalize("NFKC", text).casefold().split())
        .strip()
        .rstrip(".।!")
        .strip()
    )


def words(text):
    if not text or "?" in text or "？" in text:
        return ""
    try:
        return " ".join(tokens(clean(text))).strip()
    except Unsupported:
        return ""


ORDER = r"(?:work order|order|job)"
ARTICLE = r"(?:(?:a|an|1|new|naya|nayi|नया|नए|नई) ){0,2}"
JOB_REF = rf"{ORDER}(?: number)?(?: (\d+))?"
CREATE = r"(?:make|add|open new|बनाइए|बनाएं|बनाएँ)"
EDIT = r"(?:edit|change|revise|update|badlo|badal|बदलो|बदलें|बदल|एडिट)"


def order_start(text):
    """Return an explicit directive and optional job ID, never an incidental action."""
    phrase = words(text).removeprefix("please ").removesuffix(" please")
    for mode, verb in (("create", CREATE), ("edit", EDIT)):
        for pattern in (
            rf"{verb} {ARTICLE}{JOB_REF}",
            rf"{ARTICLE}{JOB_REF} {verb}(?: do)?",
        ):
            match = re.fullmatch(pattern, phrase)
            if match:
                return mode, int(match[1]) if match[1] is not None else None
    return None


def ambiguous_order_directive(text):
    """An incomplete or compound order directive cannot be a production report."""
    phrase = words(text.replace("?", " ").replace("？", " "))
    verb = rf"(?:{CREATE}|{EDIT})"
    return bool(
        re.search(
            rf"(?:^| ){verb} (?:(?:the|another|this|my|our) )?{ARTICLE}{ORDER}(?: |$)",
            phrase,
        )
        or re.search(
            rf"(?:^| ){JOB_REF} (?:not |nahi )?{verb}(?= (?:and|\||do|with|if|or)(?: |$)|$)",
            phrase,
        )
    )


RUPEE = r"(?:rupees?|rs\.?|inr|rupaye|rupay|rupaiye|रुपये|रुपए|रुपया|रूपये)"
PAISE = r"(?:paise|paisa|पैसे|पैसा)"


def whole(text):
    normalized = words(text)
    return int(normalized) if re.fullmatch(r"[0-9]{1,10}", normalized) else None


def fractional_digits(text):
    if re.fullmatch(r"\d{1,2}", text):
        return "".join(str(unicodedata.decimal(ch)) for ch in text)
    parts = [whole(word) for word in text.split()]
    if 1 <= len(parts) <= 2 and all(
        value is not None and value < 10 for value in parts
    ):
        return "".join(str(value) for value in parts)
    return None


def unit_rate(text):
    """An exact INR amount within the form's Decimal(12, 2) range."""
    phrase = clean(text)
    phrase = re.sub(
        r"\s+(?:per (?:piece|unit)|a piece|प्रति पीस|प्रति यूनिट)$", "", phrase
    )
    phrase = re.sub(rf"^(?:₹\s*|{RUPEE}\s+)", "", phrase)
    phrase = re.sub(rf"\s+{RUPEE}$", "", phrase)
    # Decimal punctuation, integer grouping and precision are part of the input.
    literal = re.fullmatch(
        r"(\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})(?:\.(\d{1,2}))?", phrase
    )
    if literal:
        value = Decimal(phrase.replace(",", ""))
    elif match := re.fullmatch(
        rf"(?:(.+?)\s+{RUPEE}(?:\s+(?:and|aur|और))?\s+)?(.+?)\s+{PAISE}", phrase
    ):
        rupees = whole(match[1]) if match[1] is not None else 0
        paise = whole(match[2])
        if rupees is None or paise is None or paise > 99:
            return None
        value = Decimal(rupees) + Decimal(paise).scaleb(-2)
    elif match := re.fullmatch(
        r"(.+?)\s+(?:point|decimal|पॉइंट|पॉइण्ट|दशमलव)\s+(.+)", phrase
    ):
        rupees = whole(match[1])
        digits = fractional_digits(match[2])
        if rupees is None or digits is None:
            return None
        value = Decimal(f"{rupees}.{digits}")
    else:
        rupees = whole(phrase)
        if rupees is None:
            return None
        value = Decimal(rupees)
    if value > Decimal("9999999999.99"):
        return None
    return value.quantize(Decimal("0.01"))


FIELDS = ("number", "customer", "product", "ordered", "rate")
FIELD_NAMES = {
    "number": r"job number|order number|job|जॉब नंबर|ऑर्डर नंबर",
    "customer": r"customer(?: name)?|ग्राहक|कस्टमर",
    "product": r"product(?: name)?|item|part|उत्पाद|प्रोडक्ट",
    "ordered": r"(?:ordered |order )?quantity|ordered units|मात्रा|क्वांटिटी",
    "rate": r"(?:unit |agreed )?rate|price|रेट|दर|कीमत",
}
QUESTIONS = {
    "number": (
        "What is the job number? Say a number from 1 to 9999.",
        "जॉब नंबर क्या है? एक से 9999 तक का नंबर बोलें।",
    ),
    "ordered": (
        "How many units are on this order? Say the total ordered quantity.",
        "इस ऑर्डर में कुल कितने पीस चाहिए?",
    ),
    "rate": (
        "What is the agreed rate per unit in rupees? You can also say rupees and paise.",
        "प्रति पीस तय दर कितने रुपये है? रुपये और पैसे भी बोल सकते हैं।",
    ),
    "edit": (
        "Say ‘change quantity to’ or ‘change rate to’, followed by the new value.",
        "‘मात्रा बदलो’ या ‘दर बदलो’ कहें, फिर नई संख्या बताएं।",
    ),
}
NEXT = {
    "next",
    "next options",
    "more options",
    "अगला",
    "अगले विकल्प",
    "अगला पेज",
    "अगले",
    "agle vikalp",
    "agla",
}
BACK = {
    "previous",
    "previous options",
    "back",
    "पिछला",
    "पिछले विकल्प",
    "पिछला पेज",
    "pichla",
}
REVIEW = {
    "review",
    "review order",
    "review the order",
    "show preview",
    "read back",
    "प्लान दिखाओ",
    "ऑर्डर दिखाओ",
    "dobara sunao",
    "दोबारा सुनाओ",
}


def reply(language, en, hi, kind="clarification"):
    return {
        "kind": kind,
        "message": en,
        "speech": hi if language == "hi-IN" else en,
        "speech_language": language,
        "continue_listening": True,
    }


def exact_catalogue_text(text):
    # Collapse case, spaces and hyphens for a spoken SKU. Keep every letter and digit.
    return re.sub(r"[\s\-‐‑]+", "", clean(text))


def ordinal(text):
    phrase = re.sub(
        r"^(?:option|choice|विकल्प|ऑप्शन)(?: number| नंबर)?\s+", "", clean(text)
    )
    names = {
        "first": 1,
        "second": 2,
        "third": 3,
        "पहला": 1,
        "दूसरा": 2,
        "तीसरा": 3,
        "pehla": 1,
        "dusra": 2,
        "teesra": 3,
    }
    plain = re.sub(r" (?:one|option|विकल्प|ऑप्शन)$", "", phrase)
    if plain in names:
        return names[plain]
    return whole(phrase)


def catalogue_turn(member, d, field, text, language):
    from apps.operations.models import Customer, Product

    model = Product if field == "product" else Customer
    qs = model.objects.filter(organization_id=member.organization_id).order_by(
        "name", "pk"
    )
    offset = d.get("choice_offset", 0)
    number = ordinal(text) if text else None
    entries = d.get("choice_ids", [])
    chosen = None
    if text in NEXT:
        if d.get("choice_more"):
            offset += 3
    elif text in BACK:
        offset = max(0, offset - 3)
    elif number is not None:
        if 1 <= number <= len(entries):
            chosen = qs.filter(pk=entries[number - 1]).first()
    elif text:
        # A name outside the current options can be given directly. Ambiguous
        # aliases still require an explicit numbered selection.
        key = exact_catalogue_text(text)
        matches = []
        for entry in qs.iterator():
            labels = [entry.name]
            if field == "product":
                labels.append(entry.sku)
            if key and any(exact_catalogue_text(label) == key for label in labels):
                matches.append(entry)
                if len(matches) == 2:
                    break
        if len(matches) == 1:
            chosen = matches[0]
    if chosen is not None:
        d[field], d[field + "_name"] = chosen.pk, chosen.name
        if field == "product":
            d["sku"] = chosen.sku
        d.pop("choice_ids", None)
        d.pop("choice_more", None)
        d.pop("choice_offset", None)
        return None
    page = list(qs[offset : offset + 4])
    if not page and offset:
        offset = 0
        page = list(qs[:4])
    more = len(page) > 3
    page = page[:3]
    d.update(
        choice_ids=[item.pk for item in page], choice_offset=offset, choice_more=more
    )
    names = ", ".join(
        f"{i}. {entry.name}" + (f" ({entry.sku})" if field == "product" else "")
        for i, entry in enumerate(page, 1)
    )
    hindi_field = "ग्राहक" if field == "customer" else "प्रोडक्ट"
    if not names:
        return reply(
            language,
            f"No {field} is available in this workshop. Cancel this order until the catalogue has an entry.",
            f"इस वर्कशॉप में कोई {hindi_field} उपलब्ध नहीं है। कैटलॉग में नाम जुड़ने तक यह ऑर्डर रद्द करें।",
        )
    en = f"Which {field}? {names}. Say the name or option number."
    hi = f"कौन सा {hindi_field}? {names}। नाम या विकल्प नंबर बोलें।"
    if more or offset:
        en += " Say next or previous for more options."
        hi += " और विकल्पों के लिए अगला या पिछला बोलें।"
    return reply(language, en, hi)


def order_number(text):
    # Prefixing the shared normalizer with a job label permits spoken digits
    # such as "one zero nine", while a quantity still requires one cardinal.
    phrase = words(text)
    ref = re.fullmatch(rf"{ORDER}(?: number)? (\d+)", phrase)
    if not ref:
        ref = re.fullmatch(r"job (\d+)", words("job " + text))
    return int(ref[1]) if ref else None


def change_request(text):
    for field, names in FIELD_NAMES.items():
        match = re.fullmatch(
            rf"(?:(?:change|set|update|correct)(?: the)? )?(?:{names})(?: (?:to|is|as))?(?: (.+))?",
            text,
        )
        if not match:
            continue
        value = match[1] or ""
        value = re.sub(r"^(?:badlo|बदलो|बदलें|बदलकर)(?:\s+|$)", "", value)
        return field, value
    return None


def explicit_change(text):
    """Identify a labelled correction independently of the current question."""
    phrase = clean(text)
    if re.match(r"^(?:change|set|update|correct) ", phrase) or re.search(
        r" (?:badlo|बदलो|बदलें|बदलकर)(?: |$)", phrase
    ):
        return change_request(phrase)
    return None


def spoken_value(field, text):
    # A standalone answer may repeat its label ("rate is 200 rupees").
    # Strip only this question's label; never drop a competing field or clause.
    selection = change_request(text)
    if selection and selection[0] == field and selection[1]:
        return selection[1]
    return text


def preview(d, language):
    d["step"] = "review"
    summary = f"Job {d['number']}, {d['customer_name']}, {d['product_name']}, {d['ordered']} units at ₹{d['rate']} per unit."
    action = "Create" if d["mode"] == "create" else "Update"
    en = f"{action} {summary} Say ‘Yes, confirm’, request a change, or cancel."
    hi = f"जॉब {d['number']}, ग्राहक {d['customer_name']}, प्रोडक्ट {d['product_name']}, कुल {d['ordered']} पीस, दर {d['rate']} रुपये प्रति पीस। सही हो तो कहें ‘हाँ, कन्फर्म करो’, या सुधार बताएं या रद्द करें।"
    return d, reply(language, en, hi, "order_preview")


def order_turn(member, draft, transcript, language, parsed):
    """Consume a single turn; the transaction owner handles confirmations."""
    from apps.operations.models import WorkOrder

    d = dict(draft)
    step = d.get("step", "number")
    text = clean(transcript)
    start = order_start(text)
    # The router starts a new draft or cancels an older one before passing in
    # its recognized starter. No existing work order is needed for creation.
    if start and not d.get("step"):
        text = str(start[1]) if start[1] is not None else ""
    if text in REVIEW:
        if step in {"review", "revise"}:
            return preview(d, language)
        text = ""
    change = (
        change_request(text)
        if step in {"review", "revise", "edit"}
        else explicit_change(text)
    )
    if change:
        step, text = change
        if d["mode"] == "edit" and step not in {"ordered", "rate"}:
            d["step"] = "edit"
            return d, reply(
                language,
                "For an existing order you can change its quantity or rate. Which should change?",
                "मौजूदा ऑर्डर की मात्रा या दर बदल सकते हैं। क्या बदलना है?",
            )
        if step in {"customer", "product"}:
            d.pop("choice_ids", None)
            d.pop("choice_offset", None)
            d.pop("choice_more", None)
    elif step in {"review", "revise"}:
        # Revoke readiness after an unclear purported correction. A new
        # readback or an explicit correction is required before confirmation.
        d["step"] = "revise"
        return d, reply(
            language,
            "I did not change the draft. Say what to change, or ‘review order’ for a fresh readback.",
            "ड्राफ्ट बदला नहीं है। क्या बदलना है बताएं या ‘ऑर्डर दिखाओ’ कहें।",
        )
    d["step"] = step
    if step == "edit":
        return d, reply(language, *QUESTIONS["edit"])
    if not change and step in {"customer", "product", "ordered", "rate"}:
        text = spoken_value(step, text)
    if step in {"customer", "product"}:
        response = catalogue_turn(member, d, step, text, language)
        if response:
            return d, response
    elif not text:
        return d, reply(language, *QUESTIONS[step])
    elif step == "number":
        number = order_number(text)
        if number is None or not 1 <= number <= 9999:
            return d, reply(language, *QUESTIONS[step])
        order = (
            WorkOrder.objects.select_related("customer", "product")
            .filter(organization_id=member.organization_id, number=number)
            .first()
        )
        if d["mode"] == "edit":
            if order is None:
                return d, reply(
                    language,
                    f"Job {number} does not exist here. Which existing job should I edit?",
                    f"जॉब {number} यहाँ उपलब्ध नहीं है। किस मौजूदा जॉब को बदलना है?",
                )
            d.update(
                number=order.number,
                customer=order.customer_id,
                product=order.product_id,
                customer_name=order.customer.name,
                product_name=order.product.name,
                sku=order.product.sku,
                order_id=order.pk,
                revision=order.revision,
                ordered=order.ordered,
                rate=str(order.rate),
                produced=order.produced,
                step="edit",
            )
            return d, reply(
                language,
                f"Job {number} has {order.ordered} units at ₹{order.rate} per unit. "
                + QUESTIONS["edit"][0],
                f"जॉब {number} में {order.ordered} पीस हैं। दर {order.rate} रुपये प्रति पीस है। "
                + QUESTIONS["edit"][1],
            )
        if order is not None:
            return d, reply(
                language,
                f"Job {number} already exists. Say an unused job number or cancel.",
                f"जॉब {number} पहले से मौजूद है। कोई नया जॉब नंबर बताएं या रद्द करें।",
            )
        d["number"] = number
    elif step == "ordered":
        value = re.fullmatch(r"(\d+)(?: unit)?", words(text))
        if not value or not max(1, d.get("produced", 0)) <= int(value[1]) <= 1_000_000:
            low = max(1, d.get("produced", 0))
            return d, reply(
                language,
                f"Say a whole ordered quantity between {low} and 1,000,000.",
                f"कुल मात्रा {low} से 10,00,000 के बीच पूरी संख्या में बताएं।",
            )
        d["ordered"] = int(value[1])
    elif step == "rate":
        amount = unit_rate(text)
        if amount is None:
            return d, reply(
                language,
                "Say one exact nonnegative rate, for example ‘250 rupees and 50 paise’.",
                "एक सही दर बोलें, जैसे ‘250 रुपये और 50 पैसे’।",
            )
        d["rate"] = str(amount)

    step = next((key for key in FIELDS if key not in d), None)
    if step is None:
        return preview(d, language)
    d["step"] = step
    if step in {"customer", "product"}:
        return d, catalogue_turn(member, d, step, "", language)
    return d, reply(language, *QUESTIONS[step])
