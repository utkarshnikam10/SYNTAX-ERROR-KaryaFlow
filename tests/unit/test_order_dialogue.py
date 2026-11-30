from decimal import Decimal

import pytest

from apps.voice.order_dialogue import (
    change_request,
    order_start,
    spoken_value,
    unit_rate,
)


@pytest.mark.parametrize(
    ("spoken", "expected"),
    [
        ("Create one work order", ("create", None)),
        ("Create Job one zero nine.", ("create", 109)),
        ("Add a new work order number 712", ("create", 712)),
        ("Please create a work order", ("create", None)),
        ("एक नया वर्क ऑर्डर बनाओ", ("create", None)),
        ("जॉब १०९ बनाओ।", ("create", 109)),
        ("Naya work order banao", ("create", None)),
        ("Edit work order number 218", ("edit", 218)),
        ("वर्क ऑर्डर १०९ बदलो", ("edit", 109)),
        ("Job 109", None),
        ("Do not create a work order", None),
        ("If needed create Job 109", None),
        ("Create job 109?", None),
        ("Create Job 109 and prepare dispatch", None),
        ("Create job 109 or 190", None),
    ],
)
def test_bounded_order_starter(spoken, expected):
    assert order_start(spoken) == expected


@pytest.mark.parametrize(
    ("spoken", "value"),
    [
        ("250", "250.00"),
        ("₹217.35", "217.35"),
        ("217 rupees and thirty five paise", "217.35"),
        ("सवा सौ", None),
        ("दो सौ पचास रुपये और पाँच पैसे", "250.05"),
        ("पचास पैसे", "0.50"),
        ("दो सौ पॉइंट पाँच", "200.50"),
        ("one hundred point zero five", "100.05"),
        ("शून्य", "0.00"),
        ("rupees 1,250.45 per piece", "1250.45"),
        ("no 50 rupees", None),
        ("about 75", None),
        ("five or fifty rupees", None),
        ("₹-20", None),
        ("-twenty", None),
        ("10.199", None),
        ("12.5.3", None),
        ("12 rupees and 150 paise", None),
        ("50 rupees?", None),
        ("pay 54 then 59", None),
    ],
)
def test_explicit_rupees_and_paise(spoken, value):
    assert unit_rate(spoken) == (None if value is None else Decimal(value))


@pytest.mark.parametrize(
    ("spoken", "expected"),
    [
        ("change the quantity to sixty", ("ordered", "sixty")),
        ("update the unit rate to 120 rupees", ("rate", "120 rupees")),
        ("मात्रा बदलो", ("ordered", "")),
        ("ग्राहक बदलो", ("customer", "")),
        ("change product to Pump shaft sleeve", ("product", "pump shaft sleeve")),
        ("do not change the quantity to six", None),
    ],
)
def test_explicit_order_correction(spoken, expected):
    assert change_request(spoken.lower()) == expected


def test_field_answers_may_repeat_only_the_prompted_label():
    assert spoken_value("ordered", "ordered quantity is 125 pieces") == "125 pieces"
    assert (
        spoken_value("rate", "rate is 250 rupees and 25 paise")
        == "250 rupees and 25 paise"
    )
    assert (
        spoken_value("customer", "customer is meera pump works") == "meera pump works"
    )
    assert spoken_value("ordered", "no quantity is 50") == "no quantity is 50"
    assert spoken_value("ordered", "rate is 250") == "rate is 250"
