# core/permissions.py

from rest_framework import permissions
from .models import Product

# 1. Plan-Based Permission (Max Products Limit)
class HasProductLimit(permissions.BasePermission):
    message = "Product creation limit reached for your current plan."

    def has_permission(self, request, view):
        # Only apply this logic for POST requests (creation)
        if request.method != 'POST':
            return True

        user = request.user
        if not user.is_authenticated or not user.organisation or not user.organisation.plan:
            return False

        plan = user.organisation.plan
        current_product_count = Product.objects.filter(organisation=user.organisation).count()

        return current_product_count < plan.max_products

# 2. Organisation/Group-Based Permission (Access to specific API)
class IsOrganisationAdmin(permissions.BasePermission):
    message = "You must be an 'Admin' member of your organisation to perform this action."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
            
        # Check if the user belongs to the 'Admin' group
        return user.groups.filter(name='Admin').exists()

# 3. Object-Level Permission (Users only see/edit their own organisation's products)
class IsOrganisationOwner(permissions.BasePermission):
    message = "You do not have permission to access this product."

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any user in the organisation
        if request.method in permissions.SAFE_METHODS:
            return obj.organisation == request.user.organisation
        
        # Write permissions (PUT, DELETE) only allowed if the user is in the organisation
        return obj.organisation == request.user.organisation
    