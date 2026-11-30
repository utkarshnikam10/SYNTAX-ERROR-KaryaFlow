from dataclasses import replace
from uuid import UUID

from django.utils import timezone

from apps.operations.models import VoiceSession, WorkflowExecution, WorkOrder
from apps.operations.queries import job_details, money, scoped, total
from apps.workflows.engine import (
    WorkflowProblem,
    amend,
    cancel,
    confirm,
    propose,
    reverse,
    serialize,
    withdraw_awaiting,
)

from .order_dialogue import ambiguous_order_directive
from .order_intake import handle_order_turn
from .parser import parse_command

Status = WorkflowExecution.Status
HINDI_CLARIFICATIONS = {
    "empty": "कोई शब्द सुनाई नहीं दिया। फिर से बोलें या निर्देश लिखें।",
    "job_number": "मुझे जॉब नंबर समझ नहीं आया। कृपया जॉब नंबर फिर से बताइए।",
    "number_format": "कृपया जॉब नंबर और मात्रा सही अंकों या पूरी संख्याओं में बोलें।",
    "ambiguous_quantity": "एक से ज़्यादा संख्याएँ सुनाई दीं या संख्या साफ़ नहीं है। सही मात्रा फिर से बताइए।",
    "produced_quantity": "बने हुए पीस की संख्या साफ़ नहीं सुनाई दी। कृपया सही संख्या के साथ निर्देश फिर से दें।",
    "accepted_quantity": "कितने पीस बने और कितने रिजेक्ट हुए?",
    "options": "डिस्पैच, इनवॉइस ड्राफ्ट, दोनों, या सिर्फ प्रोडक्शन में से चुनें।",
    "invoice_draft": "क्या इस जॉब के लिए इनवॉइस ड्राफ्ट बनाना है?",
    "dispatch": "क्या स्वीकार किए गए पीस डिस्पैच के लिए रिज़र्व करने हैं?",
    "mixed_intent": "एक बार में एक सवाल या एक प्रोडक्शन निर्देश दें।",
    "control": "अपना फ़ैसला साफ़ बताइए। प्लान देखने के बाद ही कहें, हाँ कन्फर्म करो।",
    "negation": "जॉब, बनी और रिजेक्ट हुई संख्या दोबारा बताइए। फिर कहें ‘सिर्फ प्रोडक्शन’, ‘सिर्फ डिस्पैच’, ‘सिर्फ इनवॉइस ड्राफ्ट’ या ‘डिस्पैच करो और इनवॉइस ड्राफ्ट बनाओ’।",
    "action_scope": "जॉब, संख्या और अभी कौन सा काम करना है, साफ़ बताइए।",
    "ineligible_goods": "केवल स्वीकार किए गए पीस डिस्पैच या इनवॉइस में शामिल हो सकते हैं। जॉब, संख्या और स्वीकार किए गए पीस के लिए काम फिर से बताइए।",
    "conditional": "शर्त वाला निर्देश दर्ज नहीं हुआ। जब काम तय हो, जॉब, संख्या और ज़रूरी कार्रवाई साफ़ बताइए।",
    "length": "दो हज़ार अक्षरों तक का छोटा निर्देश दें।",
}
HELP_EXAMPLES = {
    "hi-IN": [
        {"label": "Record production", "transcript": "प्रोडक्शन रिकॉर्ड करो"},
        {"label": "Check stock", "transcript": "चेक फिनिश स्टॉक"},
        {"label": "Check job status", "transcript": "जॉब का स्टेटस बताओ"},
    ],
    "en-IN": [
        {"label": "Record production", "transcript": "Record production"},
        {"label": "Check stock", "transcript": "Check finished stock"},
        {"label": "Check job status", "transcript": "Show job status"},
    ],
}


def spoken_reply(kind, english, hindi, language, workflow=None):
    return message(
        kind,
        english,
        workflow,
        speech=hindi if language == "hi-IN" else None,
        speech_language=language,
    )


def clarification(english, hindi, language):
    return spoken_reply("clarification", english, hindi, language)


def question(english, hindi, language):
    return clarification(english, hindi, language) | {"continue_listening": True}


def pending_question(field, job, language):
    if field == "job":
        return question(
            "Which work order? Say its job number.",
            "मुझे जॉब नंबर समझ नहीं आया। जॉब नंबर बताइए।",
            language,
        )
    if field == "produced":
        return question(
            f"How many pieces are ready for Job {job}?",
            f"जॉब {job} मिल गया। कितने पीस तैयार हुए हैं?",
            language,
        )
    if field == "rejected":
        return question(
            "How many pieces were rejected? Say zero rejected if every piece passed.",
            "कितने पीस रिजेक्ट हुए? अगर सभी पीस पास हुए, तो शून्य कहिए।",
            language,
        )
    return question(
        "Say both, dispatch only, invoice draft only, or production only.",
        "दोनों, सिर्फ डिस्पैच, सिर्फ इनवॉइस ड्राफ्ट, या सिर्फ प्रोडक्शन बोलें।",
        language,
    )


def command_help(language, *, requested=False):
    english = (
        "You can record production, check finished stock, or ask for a job's status."
    )
    hindi = "आप प्रोडक्शन दर्ज कर सकते हैं, स्टॉक देख सकते हैं, या जॉब की स्थिति पूछ सकते हैं।"
    if requested:
        english += " To add an order, say ‘Create one work order’. I’ll ask for its job number, customer, product, quantity and unit rate. For production, say the job number, how many pieces are ready, and how many were rejected. Review the plan, correct it if needed, then say ‘Yes, confirm’ to record it."
        hindi += " नया ऑर्डर बनाने के लिए कहें ‘एक नया वर्क ऑर्डर बनाओ’। मैं जॉब नंबर, ग्राहक, प्रोडक्ट, मात्रा और प्रति पीस दर पूछूँगा। प्रोडक्शन के लिए जॉब नंबर, तैयार और रिजेक्ट पीस की संख्या बताएं। प्लान जाँचें, सुधार बताएं या सही हो तो कहें ‘हाँ, कन्फर्म करो’।"
    else:
        english = "I couldn't match that request. " + english
        hindi = "मुझे यह निर्देश समझ नहीं आया। " + hindi
    return spoken_reply(
        "answer" if requested else "clarification", english, hindi, language
    ) | {
        "continue_listening": False,
        "suggestions": HELP_EXAMPLES.get(language, HELP_EXAMPLES["en-IN"]),
    }


def voice_session(member, session):
    try:
        identity = UUID(session.get("voice_session", ""))
    except (ValueError, TypeError, AttributeError):
        identity = None
    voice = VoiceSession.objects.filter(
        pk=identity, user=member.user, organization=member.organization
    ).first()
    if voice is None:
        for key in ("pending_slots", "ask_job_status", "last_job", "last_workflow"):
            session.pop(key, None)
        voice = VoiceSession.objects.create(
            user=member.user, organization=member.organization
        )
        session["voice_session"] = str(voice.pk)
    return voice


def message(kind, text, workflow=None, *, speech=None, speech_language=None):
    result = {"kind": kind, "message": text, "speech": speech or text}
    if speech_language is not None:
        result["speech_language"] = speech_language
    if workflow is not None:
        result["workflow"] = serialize(workflow)
    return result


def preview(flow, language=None):
    language = language or flow.language
    data = serialize(flow)
    billing = any(
        action["type"] == "CREATE_INVOICE_DRAFT" for action in data["actions"]
    )
    total_text = money(data["invoice_total"])
    text = f"Job {data['job']}. {data['produced']} produced, {data['accepted']} accepted, and {data['rejected']} rejected."
    hindi = (
        f"जॉब {data['job']} के {data['produced']} पीस में से {data['accepted']} स्वीकार हुए "
        f"और {data['rejected']} रिजेक्ट हुए।"
    )
    if data["reserved"]:
        text += f" Reserve {data['reserved']} units for dispatch."
        hindi += f" डिस्पैच के लिए {data['reserved']} पीस रिज़र्व होंगे।"
    if billing:
        text += f" Draft an invoice for {total_text}."
        hindi += f" {total_text.removeprefix('₹')} रुपये का इनवॉइस ड्राफ्ट बनेगा।"
    return message(
        "preview",
        f"{text} Do you confirm?",
        flow,
        speech=f"{hindi} क्या आप कन्फर्म करते हैं?" if language == "hi-IN" else None,
        speech_language=language,
    )


def receipt(flow, language=None):
    language = language or flow.language
    recorded = flow.result
    text = (
        f"Job {recorded['job']} recorded {recorded['produced']} produced, "
        f"{recorded['accepted']} accepted and {recorded['rejected']} rejected."
    )
    hindi = (
        f"जॉब {recorded['job']} का काम पूरा हुआ। {recorded['produced']} बने, "
        f"{recorded['accepted']} स्वीकार हुए और {recorded['rejected']} रिजेक्ट हुए।"
    )
    if recorded["reserved"]:
        text += f" Reserved {recorded['reserved']} units for dispatch."
        hindi += f" {recorded['reserved']} पीस डिस्पैच के लिए रिज़र्व हुए।"
    if recorded["invoice_id"]:
        text += f" Invoice draft created for {money(recorded['invoice_total'])}."
        hindi += f" {money(recorded['invoice_total']).removeprefix('₹')} रुपये का इनवॉइस ड्राफ्ट बन गया।"
    return message(
        "result",
        text,
        flow,
        speech=hindi if language == "hi-IN" else None,
        speech_language=language,
    )


def activate(
    member,
    voice,
    session,
    operation,
    identifier,
    version,
    transcript="",
    *,
    language=None,
):
    if operation == "confirm":
        pending = session.get("pending_slots")
        if pending:
            return unfinished_confirmation(language or pending.get("language", "en-IN"))
        flow = confirm(member, voice, identifier, version, transcript=transcript)
        session["last_workflow"] = str(flow.pk)
        return receipt(flow, language)
    if operation == "cancel":
        flow = cancel(member, voice, identifier, version, transcript=transcript)
        session.pop("pending_slots", None)
        return spoken_reply(
            "result",
            "Workflow cancelled. No business records were changed.",
            "वर्कफ़्लो रद्द कर दिया। कारोबार के रिकॉर्ड नहीं बदले।",
            language or flow.language,
            flow,
        )
    if operation != "undo":
        raise WorkflowProblem("This operation is unsupported.")
    flow = reverse(member, voice, identifier, version, transcript=transcript)
    return spoken_reply(
        "result",
        "Workflow reversed. The compensating entries and original history are available in Audit History.",
        "वर्कफ़्लो वापस लिया गया। मूल रिकॉर्ड और नई एंट्री ऑडिट हिस्ट्री में हैं।",
        language or flow.language,
        flow,
    )


def answer(member, voice, session, command, language):
    q = scoped(member.organization)
    if command.intent == "query_orders":
        numbers = list(
            q["orders"].order_by("number").values_list("number", flat=True)[:6]
        )
        if not numbers:
            return spoken_reply(
                "answer",
                "Your workshop has no work orders.",
                "इस वर्कशॉप में अभी कोई वर्क ऑर्डर नहीं है।",
                language,
            )
        listed = ", ".join(str(number) for number in numbers[:5])
        return spoken_reply(
            "answer",
            f"{'The first five jobs are' if len(numbers) > 5 else 'Your jobs are'} {listed}. Say ‘Open job’ and its number for details.",
            f"{'पहले पाँच जॉब नंबर हैं' if len(numbers) > 5 else 'आपके जॉब नंबर हैं'} {listed}। जानकारी के लिए जॉब नंबर बोलकर कहें ‘खोलो’।",
            language,
        )
    job = command.job if command.job is not None else session.get("last_job")
    explicit_order = (
        q["orders"]
        .select_related("product", "customer")
        .filter(number=command.job)
        .first()
        if command.job is not None
        else None
    )
    if command.job is not None and explicit_order is None:
        return missing_order(command.job, language)
    if command.intent == "query_job":
        if job is None:
            if session.get("pending_slots"):
                return clarification(
                    "Say 'Job' and its number to check status. Your production instruction is still open.",
                    "स्थिति जानने के लिए जॉब और उसका नंबर बोलें। आपका प्रोडक्शन निर्देश अभी खुला है।",
                    language,
                )
            session["ask_job_status"] = True
            return clarification(
                "Which job? Say a work order number, such as Job 104.",
                "किस जॉब की स्थिति चाहिए? जॉब नंबर बताइए।",
                language,
            )
        order = (
            explicit_order
            or q["orders"]
            .select_related("product", "customer")
            .filter(number=job)
            .first()
        )
        if order is None:
            return missing_order(job, language)
        session.pop("ask_job_status", None)
        session["last_job"] = job
        return spoken_reply(
            "answer",
            f"Job {job} has made {order.produced} of {order.ordered} units. {order.remaining} remain.",
            f"जॉब {job} के {order.ordered} में से {order.produced} पीस बन चुके हैं। {order.remaining} बाकी हैं।",
            language,
        ) | {"order_context": job_details(order)}
    if command.intent == "query_last":
        last = (
            WorkflowExecution.objects.filter(
                session=voice, organization=member.organization
            )
            .order_by("-created_at")
            .first()
        )
        if last is None:
            return spoken_reply(
                "answer",
                "This voice session has no workflows yet.",
                "इस बातचीत में अभी कोई वर्कफ़्लो नहीं है।",
                language,
            )
        if last.status == Status.AWAITING:
            return preview(last, language)
        hindi_status = {
            Status.COMPLETED: "पूरा",
            Status.CANCELLED: "रद्द",
            Status.REVERSED: "वापस लिया गया",
            Status.FAILED: "विफल",
        }
        return spoken_reply(
            "answer",
            f"Your latest workflow is Job {last.order.number}, {last.get_status_display()}.",
            f"आपके आखिरी वर्कफ़्लो का जॉब {last.order.number} है। स्थिति: {hindi_status.get(last.status, last.get_status_display())}।",
            language,
            last,
        )
    if command.intent == "query_stock":
        stock = q["inventory"]
        if explicit_order is not None:
            stock = stock.filter(product_id=explicit_order.product_id)
        available, reserved = total(stock, "available"), total(stock, "reserved")
        return spoken_reply(
            "answer",
            f"Finished inventory has {available} units available and {reserved} reserved.",
            f"तैयार स्टॉक में {available} पीस उपलब्ध हैं और {reserved} पीस रिज़र्व हैं।",
            language,
        )
    if command.intent == "query_invoice":
        bills = q["billing"].filter(status="draft")
        if command.job is not None:
            bills = bills.filter(order__number=command.job)
        if command.today:
            bills = bills.filter(created_at__date=timezone.localdate())
        amount = money(total(bills, "subtotal"))
        return spoken_reply(
            "answer",
            f"Invoice drafts{' today' if command.today else ''} total {amount}.",
            f"{'आज के ' if command.today else ''}इनवॉइस ड्राफ्ट की कुल रकम {amount.removeprefix('₹')} रुपये है।",
            language,
        )
    if command.intent == "query_rejected":
        qty = q["quality"].filter(batch__reversed_at__isnull=True)
        date_key, job_key, label = (
            "created_at__date",
            "batch__order__number",
            "rejected",
        )
    else:
        qty = q["production"].filter(reversed_at__isnull=True)
        date_key, job_key, label = "created_at__date", "order__number", "produced"
    if command.today:
        qty = qty.filter(**{date_key: timezone.localdate()})
    if command.job is not None:
        qty = qty.filter(**{job_key: command.job})
    units = total(qty, "rejected" if label == "rejected" else "quantity")
    hindi_label = "रिजेक्ट हुए" if label == "rejected" else "बने"
    return spoken_reply(
        "answer",
        f"{units} units {label}{' today' if command.today else ''}.",
        f"{'आज ' if command.today else ''}{units} पीस {hindi_label}।",
        language,
    )


def missing_order(number, language):
    return question(
        f"Job {number} was not found in this workspace. Say another job number or say ‘Create job {number}’ to start a new work order.",
        f"इस वर्कस्पेस में जॉब {number} नहीं मिला। दूसरा जॉब नंबर बताएं या नया वर्क ऑर्डर शुरू करने के लिए कहें ‘जॉब {number} बनाओ’।",
        language,
    )


def unfinished_confirmation(language):
    return clarification(
        "Your new instruction is still incomplete. Finish it or cancel it before confirming a workflow.",
        "आपका नया निर्देश अधूरा है। कन्फर्म करने से पहले उसे पूरा करें या रद्द करें।",
        language,
    )


def propose_from_command(member, voice, session, command, transcript, language, source):
    session.pop("ask_job_status", None)
    prior = session.get("pending_slots", {})
    fields = ("job", "produced", "rejected")
    full_instruction = all(getattr(command, field) is not None for field in fields)
    same_context = command.job is None or prior.get("job") in (None, command.job)
    slots = prior if same_context and not (full_instruction or command.recover) else {}
    combined = {
        field: getattr(command, field)
        if getattr(command, field) is not None
        else slots.get(field)
        for field in fields
    }
    if combined["job"] is None and command.same_job:
        combined["job"] = session.get("last_job")
    combined |= {
        "dispatch": command.dispatch or slots.get("dispatch", False),
        "invoice": command.invoice or slots.get("invoice", False),
    }
    if command.exclusive:
        combined.update(dispatch=command.dispatch, invoice=command.invoice)
    options_specified = command.options_specified or slots.get(
        "options_specified", False
    )
    parts = [*slots.get("parts", []), transcript]
    if len(parts) > 8 or sum(map(len, parts)) > 4000:
        session.pop("pending_slots", None)
        return clarification(
            "Please give the full job number and quantities in one new command.",
            "कृपया जॉब नंबर और दोनों संख्याएँ एक नए निर्देश में बताइए।",
            language,
        )
    captured = combined | {
        "parts": parts,
        "language": language,
        "options_specified": options_specified,
    }
    order = None
    if combined["job"] is not None:
        order = WorkOrder.objects.filter(
            organization=member.organization, number=combined["job"]
        ).first()
        if order is None:
            session["pending_slots"] = captured | {"job": None, "waiting": "job"}
            return missing_order(combined["job"], language)

    for field in fields:
        if combined[field] is None:
            session["pending_slots"] = captured | {"waiting": field}
            if command.recover == field:
                if field == "produced":
                    return question(
                        f"I heard Job {combined['job']}, but the produced quantity was unclear. How many pieces are ready?",
                        f"जॉब {combined['job']} सुनाई दिया। कितने पीस तैयार हुए हैं?",
                        language,
                    )
                return question(
                    f"I heard {combined['produced']} produced for Job {combined['job']}. How many pieces were rejected?",
                    f"जॉब {combined['job']} के {combined['produced']} पीस बने। कितने रिजेक्ट हुए?",
                    language,
                )
            return pending_question(field, combined["job"], language)
    accepted = combined["produced"] - combined["rejected"]
    if combined["produced"] <= 0 or combined["produced"] > order.remaining:
        session["pending_slots"] = captured | {"produced": None, "waiting": "produced"}
        return question(
            f"Job {order.number} has {order.remaining} units remaining. How many units were produced?",
            f"जॉब {order.number} में {order.remaining} पीस बाकी हैं। कितने पीस बने?",
            language,
        )
    if accepted < 0 or combined["rejected"] < 0:
        session["pending_slots"] = captured | {"rejected": None, "waiting": "rejected"}
        return question(
            f"The rejected count must be between zero and {combined['produced']}. How many were rejected?",
            f"रिजेक्ट की संख्या शून्य से {combined['produced']} के बीच होनी चाहिए। कितने पीस रिजेक्ट हुए?",
            language,
        )
    if accepted == 0 and (combined["dispatch"] or combined["invoice"]):
        session["pending_slots"] = captured | {"waiting": "options"}
        return question(
            "No pieces were accepted, so there is nothing to reserve or invoice. Record production only, or correct the rejected count?",
            "कोई पीस स्वीकार नहीं हुआ। सिर्फ प्रोडक्शन दर्ज करें या रिजेक्ट की संख्या सही करें?",
            language,
        )
    if (
        slots
        and accepted > 0
        and not options_specified
        and not (combined["dispatch"] or combined["invoice"])
    ):
        session["pending_slots"] = captured | {"waiting": "options"}
        return question(
            f"{accepted} accepted units. Prepare dispatch and an invoice draft, or record production only?",
            f"{accepted} पीस स्वीकार हुए। डिस्पैच और इनवॉइस ड्राफ्ट दोनों बनाएँ, या सिर्फ प्रोडक्शन दर्ज करें?",
            language,
        )
    flow = propose(
        member,
        voice,
        transcript="\n".join(parts),
        language=language,
        source=source,
        **combined,
    )
    session.pop("pending_slots", None)
    session["last_job"] = flow.order.number
    return preview(flow)


def handle_command(
    member,
    session,
    transcript,
    language,
    source,
    workflow_id=None,
    version=None,
    order_draft_id=None,
    order_draft_version=None,
):
    command = parse_command(transcript)
    voice = voice_session(member, session)
    pending = session.get("pending_slots", {})
    waiting = pending.get("waiting")
    if command.intent == "help":
        return command_help(language, requested=True)
    # Read-only questions can interrupt order intake without consuming its next field.
    # The last-workflow query may return a live production confirmation, so it stays
    # behind the order router while a different draft is active.
    if (
        command.intent.startswith("query_")
        and command.intent != "query_last"
        and not ambiguous_order_directive(transcript)
    ):
        return answer(member, voice, session, command, language)
    order_reply = handle_order_turn(
        member,
        voice,
        session,
        transcript,
        language,
        command,
        order_draft_id,
        order_draft_version,
        workflow_id,
    )
    if order_reply is not None:
        return order_reply
    if ambiguous_order_directive(transcript):
        withdrawn = withdraw_awaiting(member, voice, workflow_id, version, transcript)
        session.pop("pending_slots", None)
        session.pop("ask_job_status", None)
        return spoken_reply(
            "clarification",
            "Give work-order changes and production as separate instructions. To start an order, say ‘Create one work order’. To change one, say ‘Edit job’ and its number.",
            "वर्क ऑर्डर में बदलाव और प्रोडक्शन अलग-अलग बताएं। नया ऑर्डर शुरू करने के लिए कहें ‘नया वर्क ऑर्डर बनाओ’।",
            language,
            withdrawn,
        )
    if command.intent == "clarification":
        if command.problem in {
            "negation",
            "conditional",
            "action_scope",
            "ineligible_goods",
            "options",
            "number_format",
        }:
            withdrawn = withdraw_awaiting(
                member, voice, workflow_id, version, transcript
            )
            session.pop("pending_slots", None)
            session.pop("ask_job_status", None)
            restart = command.problem == "number_format" and (withdrawn or pending)
            return spoken_reply(
                "clarification",
                ("I withdrew the previous preview. " if withdrawn else "")
                + command.message
                + (" Restate the job, counts and actions." if restart else ""),
                ("पिछला प्लान रद्द कर दिया। " if withdrawn else "")
                + HINDI_CLARIFICATIONS[command.problem]
                + (" जॉब, दोनों संख्याएँ और काम दोबारा बताइए।" if restart else ""),
                language,
                withdrawn,
            )
        if command.recover:
            return propose_from_command(
                member, voice, session, command, transcript, language, source
            )
        if command.problem in {"unsupported", "empty", "job_number"}:
            if waiting:
                return pending_question(waiting, pending.get("job"), language)
            if command.problem == "unsupported":
                return command_help(language)
        return clarification(
            command.message,
            HINDI_CLARIFICATIONS.get(
                command.problem, "निर्देश साफ़ नहीं था। जॉब नंबर या ज़रूरी संख्या फिर से बताइए।"
            ),
            language,
        )
    if session.get("ask_job_status"):
        if command.intent == "number":
            command = replace(command, intent="query_job", job=command.number)
        elif (
            command.intent == "record"
            and command.job is not None
            and command.produced is None
            and command.rejected is None
            and not (command.dispatch or command.invoice)
        ):
            command = replace(command, intent="query_job")
        else:
            session.pop("ask_job_status", None)
    if command.intent.startswith("query_"):
        return answer(member, voice, session, command, language)
    if command.intent in {"number", "quantity"}:
        if waiting not in {"produced", "rejected"} and not (
            waiting == "job" and command.intent == "number"
        ):
            if waiting:
                return pending_question(waiting, pending.get("job"), language)
            return clarification(
                "Which job or quantity does that number refer to?",
                "यह संख्या किस जॉब या मात्रा के लिए है?",
                language,
            )
        command = replace(command, intent="record", **{waiting: command.number})
    if waiting == "options" and command.intent == "correct" and command.invoice:
        command = replace(command, intent="options", options_specified=True)
    if waiting and command.intent == "correct":
        if (
            command.previous_rejected is not None
            and command.previous_rejected != pending.get("rejected")
        ):
            return question(
                "That does not match the rejected count I have. Say 'change rejects to' and the exact number.",
                "यह रिजेक्ट की पिछली संख्या से मेल नहीं खाती। सही संख्या बताइए।",
                language,
            )
        command = replace(command, intent="record", previous_rejected=None)
    if command.intent == "options" and not waiting:
        if workflow_id is not None and version is not None:
            flow = amend(
                member,
                voice,
                workflow_id,
                version,
                transcript=transcript,
                dispatch=command.dispatch
                if command.exclusive or command.dispatch
                else None,
                invoice=command.invoice
                if command.exclusive or command.invoice
                else None,
            )
            if flow.version == version:
                return spoken_reply(
                    "clarification",
                    "Those actions are already in this preview. Review the quantities and say 'Yes, confirm' to execute.",
                    "ये काम पहले से प्लान में हैं। संख्याएँ जाँचकर कहें ‘हाँ, कन्फर्म करो’।",
                    language,
                    flow,
                )
            return preview(flow, language)
        withdrawn = withdraw_awaiting(member, voice, None, None, transcript)
        if withdrawn:
            return spoken_reply(
                "clarification",
                "I withdrew the previous preview. Restate the job, counts and actions for a new preview.",
                "पिछला प्लान रद्द कर दिया। नए प्लान के लिए जॉब, दोनों संख्याएँ और काम दोबारा बताइए।",
                language,
                withdrawn,
            )
        return clarification(
            "There is no pending dispatch or invoice choice. Start an instruction or review the current plan.",
            "अभी डिस्पैच या इनवॉइस का कोई विकल्प बाकी नहीं है। नया निर्देश दें या मौजूदा प्लान देखें।",
            language,
        )
    if command.intent in {"record", "options"}:
        return propose_from_command(
            member, voice, session, command, transcript, language, source
        )
    if command.intent == "cancel" and pending:
        session.pop("pending_slots", None)
        return spoken_reply(
            "result",
            "The incomplete command was cancelled.",
            "अधूरा निर्देश रद्द कर दिया।",
            language,
        )
    if command.intent == "confirm" and pending:
        return unfinished_confirmation(language)
    if workflow_id is None or version is None:
        return clarification(
            "Review the workflow first. Say 'show last workflow', then give that instruction.",
            "पहले वर्कफ़्लो देखें। आखिरी वर्कफ़्लो दिखाने को कहें, फिर निर्देश दें।",
            language,
        )
    if command.intent == "correct":
        flow = amend(
            member,
            voice,
            workflow_id,
            version,
            transcript=transcript,
            produced=command.produced,
            rejected=command.rejected,
            previous_rejected=command.previous_rejected,
            invoice=True if command.invoice else None,
        )
        return preview(flow, language)
    return activate(
        member,
        voice,
        session,
        command.intent,
        workflow_id,
        version,
        transcript,
        language=language,
    )
