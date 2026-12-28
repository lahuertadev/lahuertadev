from django.urls import path
from .views import AuditViewSet

audit_list = AuditViewSet.as_view({'get': 'list'})
audit_detail = AuditViewSet.as_view({'get': 'retrieve'})

urlpatterns = [
    path('audit/', audit_list, name='audit-list'),
    path('audit/<str:entity>/<int:pk>/', audit_detail, name='audit-detail'),
]
