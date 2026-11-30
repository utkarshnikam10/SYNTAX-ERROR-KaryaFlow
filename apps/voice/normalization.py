"""Normalize the vocabulary we can resolve deterministically from a transcript."""

import re
import unicodedata

from .hindi_numbers import HINDI_CARDINALS


def _words(groups):
    return {
        word: meaning for meaning, words in groups.items() for word in words.split()
    }


ENGLISH_NUMBERS = _words(
    {
        0: "zero",
        1: "one वन",
        2: "two टू",
        3: "three थ्री",
        4: "four फोर",
        5: "five फाइव",
        6: "six",
        7: "seven",
        8: "eight एट",
        9: "nine",
        10: "ten",
        11: "eleven",
        12: "twelve",
        13: "thirteen",
        14: "fourteen",
        15: "fifteen",
        16: "sixteen",
        17: "seventeen",
        18: "eighteen",
        19: "nineteen",
        20: "twenty",
        30: "thirty",
        40: "forty",
        50: "fifty",
        60: "sixty",
        70: "seventy",
        80: "eighty एटी ऐटी",
        90: "ninety",
    }
)
NUMBER = ENGLISH_NUMBERS | {
    word.replace("\u093c", ""): value for word, value in _words(HINDI_CARDINALS).items()
}

# Romanized "do" is also an imperative ("bana do"). Keep the original token
# available there instead of treating a request to draft an invoice as quantity 2.
ALIASES = _words(
    {
        "job": "job jobs जॉब जाब जोब",
        "number": "number num नं नंबर नम्बर क्रमांक",
        "work": "work वर्क",
        "order": "order ऑर्डर आर्डर",
        "unit": "piece pieces pcs pc unit units parts पीस पीसेस पीसस पीसज़ पीसिस पीसों यूनिट यूनिट्स युनिट इकाई इकाइयां नग टुकड़े",
        "ready": "ready complete completed finished finishing tayyar taiyar pura poora तैयार रेडी कम्प्लीट कंप्लीट कम्पलीट कंपलीट पूरा पूरे पूर्ण समाप्त फिनिश फिनिश्ड",
        "produced": "produced produce production manufacture manufactured manufacturing made बनाया बने बनी बना उत्पादन बनाए निर्मित प्रोडक्शन प्रोड्यूस प्रोड्यूस्ड",
        "reject": "reject rejects rejected rejectedunits rejection rejections रीजेक्ट रिजेक्ट रिजेक्टेड रिजेक्शन खराब ख़राब अस्वीकृत",
        "accepted": "accepted accept good passed स्वीकृत पास एक्सेप्टेड एक्सेप्ट एक्सेप्टिड अच्छे सही",
        "dispatch": "dispatch despatch डिस्पैच डिस्पेच डिसपैच डिसपैचिंग भेजने",
        "reserve": "reserve reservation रिजर्व रिज़र्व",
        "invoice": "invoice invoices invois invoicee इनवॉइस इनवाइस इन्वॉइस इन्वाइस इनवोइस इन्वोइस इनवायस इनवॉयस बिल",
        "draft": "draft draught ड्राफ्ट ड्राफ़्ट मसौदा",
        "stock": "stock stocks inventory स्टॉक स्टाक इन्वेंटरी इन्वेंट्री भंडार",
        "available": "available उपलब्ध बचा बाकी",
        "status": "status स्थिति स्टेटस स्टेट्स",
        "pending": "pending पेंडिंग लंबित",
        "amount": "amount value राशि रकम",
        "total": "total कुल टोटल",
        "today": "today aaj आज",
        "last": "last previous पिछला पिछली पिछले पिछला पिछली pichla pichhli",
        "workflow": "workflow वर्कफ़्लो वर्कफ्लो",
        "command": "command कमांड",
        "show": "show view list dikhao dikhaye dikhana दिखाओ दिखाना दिखाएँ दिखाएं",
        "check": "check inspect जाँच जांच चेक",
        "tell": "tell batao बताओ बताएं बताइए",
        "how": "how kitne kitna kitni कितने कितना कितनी",
        "yes": "yes haan han हाँ हां",
        "confirm": "confirm कन्फर्म कंफर्म कनफर्म कन्फ़र्म पुष्टि",
        "cancel": "cancel radd rad रद्द कैंसल",
        "undo": "undo reverse पूर्ववत",
        "not": "no not dont never without neither nor skip omit exclude hold avoid except mat na मत न ना बिना",
        "nahi": "nahi nahin नहीं नही",
        "or": "or ya या अथवा",
        "do": "karo kar करें करो कर कीजिए किजिए करिए",
        "make": "make create generate banao bana banaye बनाओ बना बनाएँ बनाना बनाएं बनाइए",
        "record": "record log report note likho दर्ज लिखो रिकॉर्ड रेकॉर्ड रिकार्ड नोट",
        "prepare": "prepare arrange तैयारी",
        "count": "count quantity qty मात्रा संख्या क्वांटिटी गिनती",
        "both": "both dono दोनों दोनो",
        "only": "only just sirf keval सिर्फ सिर्फ़ केवल",
        "please": "please kripya कृपया प्लीज",
        "about": "about around approximately maybe lagbhag करीब लगभग शायद तकरीबन",
        "but": "but lekin लेकिन",
        "if": "if when unless until agar jab यदि अगर तब तो",
        "and": "and aur और",
        "also": "also bhi भी",
        "same": "same usi उसी इस",
        "ke": "ke के",
        "ka": "ka का",
        "ki": "ki की",
        "se": "se से",
        "mein": "mein me में",
        "is": "is are hai hain है हैं",
        "was": "was were hue हुए हुआ हुई huye था थे थी",
        "ho": "ho हो हों",
        "done": "gaye gaya gyi गए गये गया गई गयी",
        "ofthese": "usme usmein isme ismein unme unmein jinme jinmein उसमें उसमे इसमें इसमे इनमें उनमें उनमे जिनमें जिसमे जिसमें इसके",
        "from": "from out",
        "for": "for liye लिए लिये हेतु",
        "which": "which जिनका जिनकी",
        "to": "to को",
        "rupee": "rupee rupees रुपये रुपए",
    }
)
HUNDRED = {"hundred", "sau", "सौ", "हंड्रेड"}
THOUSAND = {"thousand", "hazaar", "hazar", "हजार", "थाउजैंड"}
MAGNITUDES = HUNDRED | THOUSAND
JOB_NUMBER_PREFIX = {"job", "order", "number", "जब"}
QUANTITY_LABELS = {"ready", "produced", "reject", "accepted"}
PHRASES = {
    "what can you do": "help",
    "what does karyaflow do": "help",
    "how do i use karyaflow": "help",
    "how does this work": "help",
    "यह कैसे काम करता है": "help",
    "ये कैसे काम करता है": "help",
    "आप क्या कर सकते हैं": "help",
    "ye kaise kaam karta hai": "help",
    "karyaflow kaise use karu": "help",
    "no rejects": "zero rejected",
    "no rejections": "zero rejected",
    "no pieces were rejected": "zero rejected",
    "no units were rejected": "zero rejected",
    "none were rejected": "zero rejected",
    "can you log": "record",
    "put down": "record",
    "as rejects": "rejected",
    "failed quality": "rejected",
    "quality mein fail": "rejected",
    "क्वालिटी में फेल": "rejected",
    "ban gaye": "produced done",
    "बन गए": "produced done",
    "set the accepted pieces aside for dispatch": "reserve the accepted pieces for dispatch",
    "queue the good pieces for dispatch": "reserve the accepted pieces for dispatch",
    "write up a draft invoice": "make a draft invoice",
    "baaki dispatch": "remaining dispatch",
    "बाकी डिस्पैच": "remaining dispatch",
    "do we have on hand": "stock available",
}
PHRASE_PATTERN = re.compile(
    r"(?<!\S)(?:" + "|".join(map(re.escape, PHRASES)) + r")(?!\S)"
)


class Unsupported(ValueError):
    """A recognized phrase cannot be interpreted without guessing."""


def _below_hundred(words):
    if not words or any(word not in NUMBER for word in words):
        raise Unsupported("Please repeat the number in digits.")
    values = [NUMBER[w] for w in words]
    if len(values) == 1:
        return values[0]
    if (
        len(values) == 2
        and all(word in ENGLISH_NUMBERS for word in words)
        and values[0] >= 20
        and values[0] % 10 == 0
        and 0 < values[1] < 10
    ):
        return values[0] + values[1]
    raise Unsupported(
        "I heard more than one possible number. Please say one quantity per action."
    )


def _number(words, identifier):
    if (
        identifier
        and len(words) > 1
        and all(w in NUMBER and NUMBER[w] < 10 for w in words)
    ):
        if len(words) > 8:
            raise Unsupported("Please repeat the work order number.")
        return int("".join(str(NUMBER[w]) for w in words))
    for magnitude, size in ((THOUSAND, 1000), (HUNDRED, 100)):
        positions = [i for i, w in enumerate(words) if w in magnitude]
        if positions:
            if len(positions) != 1:
                raise Unsupported("Please repeat the number in digits.")
            idx = positions[0]
            prefix = _below_hundred(words[:idx]) if idx else 1
            if idx + 1 < len(words) and words[idx + 1] in MAGNITUDES:
                raise Unsupported("Please repeat the number in digits.")
            remainder = _number(words[idx + 1 :], False) if idx + 1 < len(words) else 0
            if not prefix or remainder >= size or (size == 100 and prefix > 9):
                raise Unsupported("Please repeat the number in digits.")
            return prefix * size + remainder
    return _below_hundred(words)


def _job_quantity_boundary(raw, index):
    if index == len(raw):
        return False
    label = ALIASES.get(raw[index])
    if label == "unit":
        return True
    if label not in QUANTITY_LABELS:
        return False
    following = raw[index + 1 : index + 3]
    return not any(word.isdecimal() or word in NUMBER for word in following)


def _business_homophones(normalized):
    # “हो गए” reports completion. Bare “हो” (e.g. “जब ... तैयार हो”)
    # leaves completion conditional and must not supply an action.
    for index, word in enumerate(normalized):
        following = normalized[index + 1 : index + 2]
        if word == "ho":
            normalized[index] = "was" if following == ["done"] else "if"
        elif word in {"आरक्षित", "रिजर्व्ड"} and following == ["do"]:
            normalized[index] = "reserve"
    for index in range(1, len(normalized) - 1):
        neighbors = (normalized[index - 1], normalized[index + 1])
        if normalized[index] == "पीछे" and neighbors == ("accepted", "dispatch"):
            normalized[index] = "unit"
        elif normalized[index] == "ड्रॉप" and neighbors == ("invoice", "make"):
            normalized[index] = "draft"
    return normalized


def tokens(transcript):
    text = unicodedata.normalize("NFKC", transcript).casefold()
    text = text.translate(str.maketrans("", "", "\u093c\u200c\u200d\ufeff"))
    text = "".join(
        str(unicodedata.decimal(ch)) if ch.isdecimal() else ch for ch in text
    )
    text = text.replace("’", "").replace("'", "")
    text = re.sub(r"\bj\s+ob(?=\s+(?:\d|number\b|no\.?\s))", "job", text)
    text = re.sub(r"(\bjob|\border|जॉब|जाब|जोब|ऑर्डर)[-‐‑](?=\d)", r"\1 ", text)
    text = re.sub(
        r"(?<!\S)(job|order|जॉब|जाब|जोब|ऑर्डर|आर्डर)\s+(no|num)\.(?=\s|\d)",
        r"\1 \2 ",
        text,
    )
    text = re.sub(r"(?<=[नं])\.(?=\s*\d)", "", text)
    text = re.sub(
        r"((?:\bjob|जॉब|जाब|जोब|जब|\border|ऑर्डर|आर्डर)(?:\s+(?:number|no\.?|नंबर|नम्बर))?\s*)#(?=\s*\d)",
        r"\1",
        text,
    )
    text = re.sub(r"#\s*(?=\d)", " job ", text)

    # Keep commas between digits only for legal Indian or international thousands.
    def grouped(match):
        raw = match.group()
        if not re.fullmatch(r"\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3}", raw):
            raise Unsupported("Please repeat the quantity as a whole number.")
        return raw.replace(",", "")

    text = re.sub(r"\d+(?:,\d+)+", grouped, text)
    if re.search(
        r"[−–‐‑-]\s*\d|\d\s*[./]\s*\d|\b(?:minus|negative|point)\b|माइनस|दशमलव", text
    ):
        raise Unsupported(
            "Use non-negative whole numbers for work orders and quantities."
        )
    text = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", text)
    text = re.sub(r"[,.;!?।:—–]+", " | ", text)
    text = " ".join(text.split())
    raw = PHRASE_PATTERN.sub(lambda match: PHRASES[match[0]], text).split()
    if len(raw) > 180:
        raise Unsupported("Please give one work order instruction at a time.")
    result = []
    idx = 0
    while idx < len(raw):
        word = raw[idx]
        if (
            word == "no"
            and result
            and result[-1] in {"job", "order"}
            and idx + 1 < len(raw)
            and (
                raw[idx + 1].isdecimal()
                or raw[idx + 1] in NUMBER
                or raw[idx + 1] in MAGNITUDES
            )
        ):
            result.append("number")
            idx += 1
            continue
        recent = result[-2:]
        previous = (
            recent[-2]
            if len(recent) == 2 and recent[-1] == "|"
            else (recent[-1] if recent else "")
        )
        if previous in JOB_NUMBER_PREFIX and word.isdecimal() and len(word) == 1:
            start = idx
            while idx < len(raw) and raw[idx].isdecimal() and len(raw[idx]) == 1:
                idx += 1
            if idx - start > 8:
                raise Unsupported("Please repeat the work order number.")
            if idx - start > 1 and _job_quantity_boundary(raw, idx):
                raise Unsupported("Separate the work order number from the quantity.")
            result.append("".join(raw[start:idx]))
            continue
        if word in NUMBER or word in MAGNITUDES:
            if word in {"do", "दो"} and (
                previous in {"make", "do", "confirm", "cancel"}
                or (idx + 1 < len(raw) and ALIASES.get(raw[idx + 1]) == "both")
            ):
                result.append("do")
                idx += 1
                continue
            group = []
            while idx < len(raw):
                word = raw[idx]
                if word in NUMBER or word in MAGNITUDES:
                    group.append(word)
                elif (
                    word == "and"
                    and group[-1:]
                    and group[-1] in MAGNITUDES
                    and idx + 1 < len(raw)
                    and raw[idx + 1] in NUMBER
                ):
                    pass
                else:
                    break
                idx += 1
            identifier = previous in JOB_NUMBER_PREFIX
            if identifier and len(group) > 1 and _job_quantity_boundary(raw, idx):
                raise Unsupported("Separate the work order number from the quantity.")
            result.append(str(_number(group, identifier)))
        else:
            if word.isdigit() and len(word) > 8:
                raise Unsupported(
                    "The number is too large. Please repeat the work order and quantities."
                )
            # Hindi "when" is also a plausible transcription of "job". Keep it
            # distinct here so the parser can check whether it introduces an ID.
            result.append(word if word == "जब" else ALIASES.get(word, word))
            idx += 1
    return _business_homophones(result)
