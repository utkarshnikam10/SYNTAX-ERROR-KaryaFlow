"""Coordinate versioned spoken order intake and the existing work-order form."""

from django.db import IntegrityError, transaction

from apps.operations.forms import OrderForm
from apps.operations.models import VoiceOrderDraft, VoiceSession, WorkOrder
from apps.operations.queries import job_details
from apps.workflows.engine import WorkflowProblem, permit, withdraw_awaiting

from .order_dialogue import REVIEW, clean, explicit_change, order_start, order_turn

Status = VoiceOrderDraft.Status
OPEN = (Status.COLLECTING, Status.REVIEW)


def public_draft(draft):
    data = draft.values
    return {
        "id": str(draft.pk),
        "version": draft.version,
        "status": draft.status,
        "mode": data["mode"],
        "number": data.get("number"),
        "customer": data.get("customer_name"),
        "product": data.get("product_name"),
        "ordered": data.get("ordered"),
        "rate": data.get("rate"),
    }


def reply(draft, kind, english, hindi, language, listen=False):
    return {
        "kind": kind,
        "message": english,
        "speech": hindi if language == "hi-IN" else english,
        "speech_language": language,
        "continue_listening": listen,
        "order_draft": public_draft(draft),
    }


def receipt(draft, language):
    number = draft.values["number"]
    created = draft.values["mode"] == "create"
    english = "created" if created else "updated"
    hindi = "बन गया" if created else "अपडेट हुआ"
    return reply(
        draft,
        "result",
        f"Job {number} {english}. To record production, say the job number and your ready and rejected counts.",
        f"जॉब {number} {hindi}। प्रोडक्शन के लिए जॉब नंबर, तैयार और रिजेक्ट पीस की संख्या बताइए।",
        language,
        True,
    ) | {"order_context": job_details(draft.order)}


def persist_reviewed(member, draft):
    data = draft.values
    order = None
    if data["mode"] == "edit":
        order = (
            WorkOrder.objects.select_for_update()
            .filter(
                organization=member.organization,
                pk=data.get("order_id"),
                number=data["number"],
            )
            .first()
        )
        if order is None or data.get("revision") != order.revision:
            raise ValueError("The work order changed after review.")
    form = OrderForm(member.organization, data, order=order)
    if not form.is_valid():
        raise ValueError("The reviewed values are no longer valid.")
    if (form.cleaned_data["customer"].name, form.cleaned_data["product"].name) != (
        data["customer_name"],
        data["product_name"],
    ):
        raise ValueError("The catalogue changed after review.")
    if (
        data["mode"] == "create"
        and WorkOrder.objects.filter(
            organization=member.organization, number=data["number"]
        ).exists()
    ):
        raise ValueError("That job number is already in use.")
    return form.persist(member)


def handle_order_turn(
    member,
    voice,
    session,
    transcript,
    language,
    command,
    identifier,
    version,
    workflow_id=None,
):
    starter = order_start(transcript)
    drafts = VoiceOrderDraft.objects.filter(session=voice)
    if not (starter or identifier or drafts.filter(status__in=OPEN).exists()):
        return None
    with transaction.atomic():
        # Shared lock order with production proposals: membership, session, draft.
        permit(member, voice)
        VoiceSession.objects.select_for_update().get(pk=voice.pk)
        if identifier is not None:
            draft = drafts.select_for_update().filter(pk=identifier).first()
            if draft is None:
                raise WorkflowProblem(
                    "That work-order preview is unavailable in this voice session."
                )
            reviewing = clean(transcript) in REVIEW
            if (type(version) is not int or version != draft.version) and not reviewing:
                raise WorkflowProblem(
                    "That order preview is outdated. Say ‘review order’ to hear the current details."
                )
            if draft.status == Status.COMPLETED and command.intent == "confirm":
                return receipt(draft, language)
            if draft.status not in OPEN:
                if not reviewing:
                    raise WorkflowProblem(
                        "This work-order conversation is closed. Say ‘review order’ to check the current draft."
                    )
                active = drafts.select_for_update().filter(status__in=OPEN).first()
                if active is None:
                    return reply(
                        draft,
                        "answer",
                        "This order conversation has closed. Say a new instruction.",
                        "यह ऑर्डर बातचीत समाप्त हो गई है। नया निर्देश बोलें।",
                        language,
                        True,
                    )
                draft = active
        else:
            draft = drafts.select_for_update().filter(status__in=OPEN).first()
        if starter and not (draft and explicit_change(transcript)):
            if draft:
                draft.status = Status.CANCELLED
                draft.save(update_fields=["status"])
            withdraw_awaiting(member, voice, None, None, transcript)
            for key in ("pending_slots", "ask_job_status"):
                session.pop(key, None)
            draft = VoiceOrderDraft(
                session=voice, instruction=transcript, values={"mode": starter[0]}
            )
        elif draft is None:
            return None
        elif command.intent == "cancel":
            draft.status = Status.CANCELLED
            draft.save(update_fields=["status"])
            return reply(
                draft,
                "result",
                "Work-order changes cancelled.",
                "वर्क ऑर्डर में बदलाव रद्द किए।",
                language,
            )
        elif command.intent == "confirm":
            if (
                draft.status != Status.REVIEW
                or identifier is None
                or workflow_id is not None
            ):
                message = "Finish reviewing the work order before confirming it."
                if draft.status == Status.REVIEW:
                    data = draft.values
                    message = f"Review Job {data['number']}, {data['customer_name']}, {data['product_name']}, {data['ordered']} units at ₹{data['rate']} per unit. Then say ‘Yes, confirm’."
                    hindi = f"जॉब {data['number']}, ग्राहक {data['customer_name']}, प्रोडक्ट {data['product_name']}, {data['ordered']} पीस, प्रति पीस {data['rate']} रुपये। जाँचकर कन्फर्म करें।"
                else:
                    hindi = "कन्फर्म करने से पहले वर्क ऑर्डर की जानकारी पूरी करें।"
                return reply(
                    draft,
                    "order_preview"
                    if draft.status == Status.REVIEW
                    else "clarification",
                    message,
                    hindi,
                    language,
                    True,
                )
            try:
                with transaction.atomic():
                    draft.order = persist_reviewed(member, draft)
            except (ValueError, IntegrityError) as exc:
                draft.status = Status.CANCELLED
                draft.save(update_fields=["status"])
                reason = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "That job number is already in use."
                )
                return reply(
                    draft,
                    "clarification",
                    reason
                    + " Start a fresh order instruction to review the current details.",
                    "ऑर्डर की जानकारी बदल गई या मान्य नहीं है। नई जानकारी के साथ निर्देश फिर से शुरू करें।",
                    language,
                    True,
                )
            draft.status = Status.COMPLETED
            draft.confirmation = transcript
            draft.save(update_fields=["status", "order", "confirmation"])
            session["last_job"] = draft.order.number
            return receipt(draft, language)
        values, response = order_turn(
            member, draft.values, transcript, language, command
        )
        if not draft._state.adding:
            draft.version += 1
        draft.values = values
        draft.status = (
            Status.REVIEW if response["kind"] == "order_preview" else Status.COLLECTING
        )
        draft.save()
        return response | {"order_draft": public_draft(draft)}
