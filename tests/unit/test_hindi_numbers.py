import pytest

from apps.voice.parser import parse_command

# Reference spellings are checked independently of the parser's alias dictionary.
HINDI = """
शून्य एक दो तीन चार पाँच छह सात आठ नौ
दस ग्यारह बारह तेरह चौदह पन्द्रह सोलह सत्रह अठारह उन्नीस
बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस
तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस
चालीस इकतालीस बयालीस तैंतालीस चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास
पचास इक्यावन बावन तिरेपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ
साठ इकसठ बासठ तिरेसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर
सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी
अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी
नब्बे इक्यानबे बानबे तिरानबे चौरानबे पंचानबे छियानबे सत्तानबे अट्ठानबे निन्यानबे
""".split()

ROMAN = """
shunya ek do teen chaar paanch chhe saat aath nau
das gyarah barah terah chaudah pandrah solah satrah atharah unnees
bees ikkees baais teis chaubees pachchees chhabbees sattais atthais untees
tees iktees battees taintees chauntees paintees chhattees saintees adtees untalees
chalees iktalees bayalees taintalees chauvalees paintalees chhiyalees saintalees adtalees unchaas
pachaas ikyavan bavan tirepan chauvan pachpan chhappan sattavan atthavan unsath
saaṭh iksath baasath tiresath chaunsath painsath chhiyasath sadsath adsath unhattar
sattar ikhattar bahattar tihattar chauhattar pachhattar chhihattar satahattar athhattar unaasi
assi ikyasi bayasi tirasi chaurasi pachasi chhiyasi sattasi atthasi navasi
nabbe ikyanve baanve tiranve chauranve pachanve chhiyanve sattanve atthanve ninyanve
""".split()


@pytest.mark.parametrize("value", range(100))
def test_hindi_cardinal_in_both_scripts(value):
    for word in (HINDI[value], ROMAN[value]):
        answer = parse_command(word)
        assert (answer.intent, answer.number) == ("number", value), word
        # Exercise the same word as a rejection count against different order IDs.
        job = value + 760
        command = parse_command(f"Job {job}, 120 ready, {word} rejected.")
        assert (command.intent, command.job, command.produced, command.rejected) == (
            "record",
            job,
            120,
            value,
        ), word


@pytest.mark.parametrize(
    ("phrase", "job", "produced", "rejected"),
    [
        ("जॉब इकतालीस के इक्यासी पीस तैयार, शून्य रिजेक्ट।", 41, 81, 0),
        ("जॉब अड़तीस के तिरासी पीस तैयार, सात रिजेक्ट।", 38, 83, 7),
        ("Job iktaalis ke pachaasi pieces ready, do rejected.", 41, 85, 2),
        ("Job pandrah, इकसठ pieces ready, gyarah rejected.", 15, 61, 11),
        ("Job दो सौ पाँच के तीन हज़ार चार सौ पचासी पीस तैयार, तेईस रिजेक्ट।", 205, 3485, 23),
    ],
)
def test_hindi_business_quantities(phrase, job, produced, rejected):
    command = parse_command(phrase)
    assert (command.intent, command.job, command.produced, command.rejected) == (
        "record",
        job,
        produced,
        rejected,
    )


@pytest.mark.parametrize(
    ("phrase", "expected"),
    [
        ("सौ", 100),
        ("एक सौ इक्यासी", 181),
        ("do hazaar", 2000),
        ("बयासी हज़ार पाँच सौ इकतालीस", 82541),
        ("ninety-nine thousand two hundred and one", 99201),
    ],
)
def test_bounded_hundred_thousand_composition(phrase, expected):
    command = parse_command(phrase)
    assert (command.intent, command.number) == ("number", expected)


@pytest.mark.parametrize(
    "quantity",
    [
        "सौ हज़ार",
        "two hundred thousand",
        "एक सौ दो सौ",
        "सत्तर एक",
        "बीस तीन",
        "sixty चार",
        "इक्यासी तिरासी",
        "saath",
        "one thousand hundred",
        "jeerasi",
    ],
)
def test_ambiguous_or_out_of_grammar_number_never_creates_business_plan(quantity):
    assert (
        parse_command(f"Job 315, {quantity} pieces ready, four rejected").intent
        == "clarification"
    )
