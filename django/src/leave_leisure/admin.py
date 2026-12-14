from datetime import datetime
import requests

from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.core.management import call_command
from django.shortcuts import redirect, render
from django.urls import path
from django.utils.translation import gettext_lazy as _

from .models import *
from .forms.admin_forms import *


# --------------------------
# User Admin
# --------------------------
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {
            'fields': ('first_name', 'last_name', 'email', 'gender', 'date_joined_work', 'profile_picture')
        }),
        (_('Work info'), {'fields': ('department', 'role')}),
        (_('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username', 'email', 'first_name', 'last_name', 'gender', 'date_joined_work',
                'department', 'role', 'profile_picture', 'password1', 'password2'
            ),
        }),
    )

    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'department', 'is_staff', 'attendance_rate', 'approval_rate')
    list_filter = ('role', 'department', 'is_staff', 'is_superuser', 'gender')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('username',)

    def get_readonly_fields(self, request, obj=None) -> list:
        if obj and obj.role == 'employee' and not obj.is_superuser:
            return list(self.readonly_fields) + ['username']
        return list(self.readonly_fields)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Only ensure balances on creation, and only if LeaveTypes exist
        from leave_leisure.services import ensure_all_leave_balances_for_user
        from leave_leisure.models import LeaveType
        if not change and LeaveType.objects.exists():
            ensure_all_leave_balances_for_user(obj)


# --------------------------
# Department Admin
# --------------------------
@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'description')
    search_fields = ('name', 'code')
    ordering = ('name',)

    def get_urls(self):
        custom_urls = [
            path('load-public/', self.admin_site.admin_view(self.load_public), name='load-public-departments'),
            path('load-private/', self.admin_site.admin_view(self.load_private), name='load-private-departments'),
        ]
        return custom_urls + super().get_urls()

    def _load_departments(self, request, fixture_name, label):
        try:
            call_command('loaddata', fixture_name)
            self.message_user(request, f"{label} departments loaded.", messages.SUCCESS)
        except Exception as e:
            self.message_user(request, f"Error loading {label.lower()} departments: {e}", messages.ERROR)
        return redirect('..')

    def load_public(self, request):
        return self._load_departments(request, 'public_departments.json', 'Public')

    def load_private(self, request):
        return self._load_departments(request, 'private_departments.json', 'Private')


# --------------------------
# Holiday Admin
# --------------------------
@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'end_date', 'is_recurring')
    list_filter = ('is_recurring', 'start_date')
    search_fields = ('name',)
    ordering = ('start_date',)
    date_hierarchy = 'start_date'
    fields = ('name', 'start_date', 'end_date', 'is_recurring')

    def get_urls(self):
        custom_urls = [
            path('import-holidays/', self.admin_site.admin_view(self.import_holidays_view), name='import-holidays'),
        ]
        return custom_urls + super().get_urls()

    def import_holidays_view(self, request):
        detected_country = "US"
        try:
            ip_info = requests.get("https://ipapi.co/json/").json()
            if ip_info.get("country"):
                detected_country = ip_info["country"]
        except Exception as e:
            messages.warning(request, f"Auto-detection failed: {e}")

        if request.method == "POST":
            country_code = request.POST.get('country_code', detected_country).upper()
            year = datetime.now().year

            try:
                url = f'https://date.nager.at/api/v3/PublicHolidays/{year}/{country_code}'
                response = requests.get(url)
                response.raise_for_status()
                data = response.json()

                count = 0
                for item in data:
                    obj, created = Holiday.objects.get_or_create(
                        name=item['localName'],
                        start_date=item['date'],
                        end_date=item['date'],
                        defaults={'is_recurring': True}
                    )
                    if created:
                        count += 1

                self.message_user(request, f"{count} holidays imported for {country_code}", messages.SUCCESS)
            except Exception as e:
                self.message_user(request, f"Error fetching holidays: {e}", messages.ERROR)
            return redirect("..")

        return render(request, "admin/holiday_import.html", context={"detected_country": detected_country})


# --------------------------
# Absence Admin
# --------------------------
@admin.register(Absence)
class AbsenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'reason')
    list_filter = ('date', 'user__department')
    search_fields = ('user__first_name', 'user__last_name', 'user__username')
    date_hierarchy = 'date'

    def get_queryset(self, request):
        return super().get_queryset(request).exclude(user__role='admin')


# --------------------------
# LeaveType Admin
# --------------------------
@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    form = LeaveTypeForm
    list_display = ("name", "max_days", "icon_class", "short_description")
    list_filter = ("female_only",)
    list_editable = ("max_days", "icon_class")
    search_fields = ("name", "description")
    ordering = ("name",)

    @admin.display(description="Description")
    def short_description(self, obj):
        return f"{obj.description[:75]}..." if len(obj.description) > 75 else obj.description


# --------------------------
# LeaveRequest Admin
# --------------------------
@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = (
        "user", "leave_type", "start_date", "end_date", "get_period",
        "status", "requested_on", "actioned_by", "actioned_on"
    )
    list_filter = ("status", "leave_type", "start_date", "end_date",)
    search_fields = ("user__username", "leave_type__name", "reason")

    def get_queryset(self, request):
        return super().get_queryset(request).exclude(user__role='admin')

    def get_form(self, request, obj=None, change=False, **kwargs):
        kwargs['form'] = LeaveRequestAddForm if obj is None else LeaveRequestChangeForm
        return super().get_form(request, obj, change, **kwargs)

    def save_model(self, request, obj, form, change):
        if change:
            old_obj = LeaveRequest.objects.get(pk=obj.pk)
            if old_obj.status != obj.status and obj.status in ['approved', 'rejected', 'cancelled']:
                obj.actioned_by = request.user
                from django.utils.timezone import now
                obj.actioned_on = now()
        super().save_model(request, obj, form, change)


# --------------------------
# LeaveBalance Admin
# --------------------------
@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = ('user', 'leave_type', 'balance_days_display')
    readonly_fields = ('balance_days_display',)
    search_fields = ('user__username', 'leave_type__name')
    list_filter = ('leave_type',)

    def get_queryset(self, request):
        return super().get_queryset(request).exclude(user__role='admin')

    @admin.display(description="Leave Balance (days)")
    def balance_days_display(self, obj):
        return obj.balance_days

    def has_add_permission(self, request):
        return False

    def get_readonly_fields(self, request, obj=None):
        base = super().get_readonly_fields(request, obj)
        return list(base) + ['user', 'leave_type'] if obj else base
    

# --------------------------
# LeaveSettings Admin
# --------------------------
@admin.register(LeaveSettings)
class LeaveSettingsAdmin(admin.ModelAdmin):
    list_display = ("workdays",)

    def has_add_permission(self, request):
        # Only allow adding if there are no LeaveSettings yet
        return not LeaveSettings.objects.exists()