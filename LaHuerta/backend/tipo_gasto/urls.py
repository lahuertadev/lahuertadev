from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ExpenseTypeViewSet

router = DefaultRouter()
router.register(r'type_expense', ExpenseTypeViewSet, basename='type_expense')

urlpatterns = [
    path('', include(router.urls)),
]
