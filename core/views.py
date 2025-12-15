# core/views.py

from rest_framework import generics, permissions
from rest_framework_simplejwt.views import TokenObtainPairView
from channels.layers import get_channel_layer
from .serializers import SignupSerializer, ProductSerializer
from .models import Product
from .permissions import HasProductLimit, IsOrganisationOwner
import boto3
import json
from rest_framework.views import APIView
from rest_framework.response import Response
from .permissions import IsOrganisationAdmin
from django.core.cache import cache





# Define a key for the list cache that is unique per organization
def get_org_product_list_cache_key(user):
    return f"org_products:{user.organisation.id}"

# 1. Signup API
class SignupView(generics.CreateAPIView):
    serializer_class = SignupSerializer
    permission_classes = [permissions.AllowAny]

# 2. Login API (Uses Simple JWT's standard view)
# You don't need to define this view if you use the URL from simplejwt.


# 3. Product APIs
class ProductListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticated, HasProductLimit]

    # --- 1. Custom GET logic: Access (Retrieve) from Redis Cache ---
    def get(self, request, *args, **kwargs):
        cache_key = get_org_product_list_cache_key(request.user)
        
        # Try to get data from Redis
        cached_data = cache.get(cache_key)
        
        if cached_data:
            print(f"DEBUG: Cache HIT for {cache_key}")
            # Return cached data directly
            return self.get_paginated_response(cached_data) 

        # Cache MISS: Proceed to database query
        print(f"DEBUG: Cache MISS for {cache_key}. Fetching from DB.")
        response = super().get(request, *args, **kwargs)
        
        # Cache the result before returning
        # Note: We cache the response data, not the QuerySet object
        cache.set(cache_key, response.data, timeout=300) # Cache for 5 minutes
        
        return response

    def get_queryset(self):
        # Base QuerySet (only run on cache MISS)
        return Product.objects.filter(organisation=self.request.user.organisation)

    # --- 2. Custom POST logic: Creation and Cache Invalidation ---
    def perform_create(self, serializer):
        # 1. Save the new product to the PostgreSQL/RDBMS database
        new_product = serializer.save(organisation=self.request.user.organisation)

        # 2. Invalidate the list cache
        cache_key = get_org_product_list_cache_key(self.request.user)
        cache.delete(cache_key)
        print(f"DEBUG: POST successful. DELETED cache key: {cache_key}")
        
        # 3. (Optional) Single-object Caching: Cache the newly created object for immediate read
        # single_cache_key = f"product:{new_product.id}"
        # cache.set(single_cache_key, self.serializer_class(new_product).data, timeout=300)

class ProductRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ProductSerializer
    # Apply object-level permission
    permission_classes = [permissions.IsAuthenticated, IsOrganisationOwner]
    lookup_field = 'pk'

    def get_queryset(self):
        # Ensure the user can only retrieve/update/delete products in their org
        return Product.objects.filter(organisation=self.request.user.organisation)

# 4. Custom API (Example of a plan/group restricted API)
# We will use the IsOrganisationAdmin permission for this.

class ReportAccessView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOrganisationAdmin]

    def get(self, request, *args, **kwargs):
        # Plan-based access check (in addition to IsOrganisationAdmin for groups)
        if request.user.organisation.plan.can_access_reports:
            return Response({"message": f"Welcome Admin! Detailed Report Data for {request.user.organisation.name}."})
        else:
            return Response({"message": "Your current plan does not allow access to detailed reports."}, status=403)