from django.urls import path
from .views import AuditViewSet

audit_detail = AuditViewSet.as_view({'get': 'retrieve'})

urlpatterns = [
    path('audit/<str:entity>/<int:pk>/', audit_detail, name='audit-detail'),
]
