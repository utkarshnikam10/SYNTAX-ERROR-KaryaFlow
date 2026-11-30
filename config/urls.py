from django.urls import path

from . import views

urlpatterns = [
    path("", views.workspace, name="workspace"),
    path("health/", views.health),
    path("api/state/", views.api_state),
    path("api/work-orders/<int:number>/", views.api_work_order),
    path("api/voice/", views.api_voice),
    path("api/workflows/<uuid:identifier>/<str:action>/", views.api_workflow),
    path("demo/reset/", views.reset_demo),
    path("orders/manage/", views.manage_orders),
    path("orders/manage/<int:number>/", views.manage_orders),
    path("billing/drafts/<uuid:identifier>/pdf/", views.invoice_pdf),
    path("<slug:screen>/", views.workspace),
]
