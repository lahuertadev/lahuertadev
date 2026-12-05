from django.urls import path
from .views import BuyViewSet

buy_list    = BuyViewSet.as_view({'get': 'list', 'post': 'create'})
buy_bulk    = BuyViewSet.as_view({'post': 'bulk_create'})
buy_detail  = BuyViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update'})
buy_cancel  = BuyViewSet.as_view({'post': 'cancel'})

urlpatterns = [
    path('buy/', buy_list, name='buy-list'),
    path('buy/bulk/', buy_bulk, name='buy-bulk'),
    path('buy/<int:pk>/', buy_detail, name='buy-detail'),
    path('buy/<int:pk>/cancel/', buy_cancel, name='buy-cancel'),
]
