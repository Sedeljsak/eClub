from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'vloga', 'klub', 'is_active')
    list_filter = ('vloga', 'klub', 'is_active')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('eClub podatki', {'fields': ('vloga', 'klub')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('eClub podatki', {'fields': ('first_name', 'last_name', 'vloga', 'klub')}),
    )
