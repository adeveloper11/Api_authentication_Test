# core/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Organisation, Plan, Product

# Customize the User admin to show organisation and plan
class CustomUserAdmin(UserAdmin):
    # Customize fields shown in admin
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
        ('Organisation/Plan Info', {'fields': ('organisation',)}),
    )
    list_display = ('email', 'first_name', 'last_name', 'is_staff', 'organisation')
    search_fields = ('email', 'organisation__name')
    ordering = ('email',)

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Organisation)
admin.site.register(Plan)
admin.site.register(Product)

# Note: Groups are managed under the 'Authentication and Authorization' section.