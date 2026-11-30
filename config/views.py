import json
from uuid import UUID

from django.contrib.auth import login, logout
from django.core.exceptions import RequestDataTooBig
from django.db import DatabaseError, IntegrityError, connection
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.operations.demo import create_demo_membership, seed_orders
from apps.operations.forms import OrderForm
from apps.operations.models import Invoice, Membership, WorkOrder
from apps.operations.queries import job_details, snapshot
from apps.voice.service import activate, handle_command, message, voice_session
from apps.workflows.engine import WorkflowProblem

SCREENS = [
    ("overview", "Command Centre"),
    ("voice", "Voice Workspace"),
    ("orders", "Work Orders"),
    ("production", "Production"),
    ("quality", "Quality Control"),
    ("inventory", "Inventory"),
    ("dispatch", "Dispatch"),
    ("billing", "Billing"),
    ("customers", "Customers"),
    ("analytics", "Business Intelligence"),
    ("audit", "Audit History"),
]
LANGUAGES = {"en-IN", "hi-IN", "en-US"}


def member_for(request):
    if not request.user.is_authenticated:
        return None
    return (
        Membership.objects.filter(user=request.user)
        .select_related("organization", "user")
        .first()
    )


def login_demo(request):
    member = create_demo_membership()
    login(request, member.user, backend="django.contrib.auth.backends.ModelBackend")
    request.session["demo_order_examples_v2"] = True
    return member


@require_GET
@never_cache
@ensure_csrf_cookie
def workspace(request, screen="voice"):
    if screen not in {slug for slug, _ in SCREENS}:
        raise Http404
    member = member_for(request)
    if member is None:
        if request.user.is_authenticated:
            return HttpResponse(
                "This account has no organization membership.", status=403
            )
        member = login_demo(request)
    elif member.organization.demo and not request.session.get("demo_order_examples_v2"):
        seed_orders(member.organization)
        request.session["demo_order_examples_v2"] = True
    return render(
        request,
        "workspace.html",
        {
            "screen": screen,
            "demo": member.organization.demo,
        },
    )


@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


def json_error(text, code):
    return JsonResponse(message("error", text), status=code)


def csrf_failure(request, reason=""):
    return json_error(
        "This page session changed. Reload the workspace and try again.", 403
    )


def body(request):
    if request.content_type != "application/json":
        raise ValueError("Send a JSON object.")
    try:
        data = json.loads(request.body)
    except (ValueError, RequestDataTooBig):
        raise ValueError("The request is not valid JSON.") from None
    if not isinstance(data, dict):
        raise ValueError("Send a JSON object.")
    return data


def version_from(data, key="version"):
    v = data.get(key)
    if type(v) is not int or v < 1:
        raise ValueError("A current workflow version is required.")
    return v


@require_GET
@never_cache
def api_state(request):
    member = member_for(request)
    if member is None:
        return json_error("Open the workspace to start your session.", 401)
    return JsonResponse(snapshot(member))


@require_GET
@never_cache
def api_work_order(request, number):
    member = member_for(request)
    if member is None:
        return json_error("Open the workspace to start your session.", 401)
    order = (
        WorkOrder.objects.filter(organization=member.organization, number=number)
        .select_related("customer", "product")
        .first()
    )
    if order is None:
        return json_error("That work order was not found in your workshop.", 404)
    return JsonResponse({"job": job_details(order)})


@require_POST
def api_voice(request):
    member = member_for(request)
    if member is None:
        return json_error("Open the workspace to start your session.", 401)
    try:
        data = body(request)
        transcript, language, source = (
            data.get("transcript"),
            data.get("language"),
            data.get("source"),
        )
        if (
            not isinstance(transcript, str)
            or not transcript.strip()
            or len(transcript) > 2000
        ):
            raise ValueError("Send a transcript of 1 to 2,000 characters.")
        if not isinstance(language, str) or language not in LANGUAGES:
            raise ValueError("Choose a supported speech language.")
        if not isinstance(source, str) or source not in {"manual", "microphone"}:
            raise ValueError("Choose microphone or manual transcript input.")
        identifier, version = None, None
        if data.get("workflow_id") is not None:
            try:
                identifier = UUID(str(data["workflow_id"]))
            except ValueError:
                raise ValueError("Invalid workflow identifier.") from None
            version = version_from(data)
        draft_id, draft_version = None, None
        if data.get("order_draft_id") is not None:
            try:
                draft_id = UUID(str(data["order_draft_id"]))
            except ValueError:
                raise ValueError("Invalid work-order draft identifier.") from None
            draft_version = version_from(data, "order_draft_version")
        result = handle_command(
            member,
            request.session,
            transcript.strip(),
            language,
            source,
            identifier,
            version,
            draft_id,
            draft_version,
        )
    except WorkflowProblem as exc:
        return json_error(str(exc), 409)
    except ValueError as exc:
        return json_error(str(exc), 400)
    return JsonResponse(result)


@require_POST
def api_workflow(request, identifier, action):
    if action not in {"confirm", "cancel", "undo"}:
        raise Http404
    member = member_for(request)
    if member is None:
        return json_error("Open the workspace to start your session.", 401)
    try:
        data = body(request)
        version = version_from(data)
        language = data.get("language")
        if language is not None and (
            not isinstance(language, str) or language not in LANGUAGES
        ):
            raise ValueError("Choose a supported speech language.")
        result = activate(
            member,
            voice_session(member, request.session),
            request.session,
            action,
            identifier,
            version,
            language=language,
        )
    except WorkflowProblem as exc:
        return json_error(str(exc), 409)
    except ValueError as exc:
        return json_error(str(exc), 400)
    return JsonResponse(result)


@require_POST
def reset_demo(request):
    member = member_for(request)
    if member is None or not member.organization.demo:
        return json_error("Only a fictional demo workspace can be reset here.", 403)
    if request.POST.get("confirmation") != "reset-demo":
        return json_error("Confirm the fresh demo before continuing.", 400)
    logout(request)
    login_demo(request)
    return redirect(reverse("workspace"))


@require_http_methods(["GET", "POST"])
def manage_orders(request, number=None):
    member = member_for(request)
    if member is None:
        return redirect("workspace")
    if member.role not in {Membership.Role.SUPERVISOR, Membership.Role.OWNER}:
        return HttpResponse(
            "A supervisor or owner must manage work orders.", status=403
        )
    orders = WorkOrder.objects.filter(organization=member.organization).order_by(
        "number"
    )
    order = orders.filter(number=number).first() if number is not None else None
    if number is not None and order is None:
        raise Http404
    form = OrderForm(
        member.organization,
        request.POST if request.method == "POST" else None,
        order=order,
    )
    if request.method == "POST" and form.is_valid():
        try:
            form.persist(member)
        except ValueError as exc:
            form.add_error(None, str(exc))
        except IntegrityError:
            form.add_error("number", "A work order with that number already exists.")
        else:
            return redirect("/orders/")
    return render(
        request,
        "order_manage.html",
        {"form": form, "order": order, "orders": orders[:30]},
    )


@require_GET
@never_cache
def invoice_pdf(request, identifier):
    member = member_for(request)
    if member is None:
        raise Http404
    invoice = (
        Invoice.objects.filter(pk=identifier, order__organization=member.organization)
        .select_related("order")
        .first()
    )
    if invoice is None:
        raise Http404
    from apps.operations.invoice_pdf import build_invoice_pdf

    response = HttpResponse(build_invoice_pdf(invoice), content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="job-{invoice.order.number}-{invoice.status}.pdf"'
    )
    return response
