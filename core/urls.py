# core/urls.py

from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import SignupView, ProductListCreateView, ProductRetrieveUpdateDestroyView, ReportAccessView

urlpatterns = [
    # --- Authentication APIs ---
    path('auth/signup/', SignupView.as_view(), name='signup'),
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'), # Uses email/password
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # --- Product APIs ---
    path('products/', ProductListCreateView.as_view(), name='product-list-create'),
    path('products/<int:pk>/', ProductRetrieveUpdateDestroyView.as_view(), name='product-detail'),

    # --- Custom Restricted API ---
    path('reports/detailed/', ReportAccessView.as_view(), name='detailed-reports'),
]