from django.db import models
from django.core.exceptions import ValidationError
from .user import User


class LeaveType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField()
    max_days = models.PositiveIntegerField()

    female_only = models.BooleanField(default=False)
    icon_class = models.CharField(max_length=50, default='fa-calendar', help_text='FontAwesome icon class (e.g. fa-briefcase, fa-user-injured)')

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            from leave_leisure.services import ensure_leave_balance_for_all_users
            ensure_leave_balance_for_all_users(self)

    def delete(self, *args, **kwargs):
        from leave_leisure.models.leave import LeaveBalance
        # Delete all LeaveBalance objects for this LeaveType
        LeaveBalance.objects.filter(leave_type=self).delete()
        return super().delete(*args, **kwargs)


class LeaveBalance(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('user', 'leave_type')

    @property
    def balance_days(self):
        from leave_leisure.services import calculate_leave_balance
        return calculate_leave_balance(self.user, self.leave_type)

    @property
    def days_used(self):
        max_days = getattr(self.leave_type, 'max_days', 0) or 0
        return max_days - (self.balance_days or 0)

    def __str__(self):
        return f"{self.user} - {self.leave_type}: {self.balance_days}"


class LeaveRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    requested_on = models.DateTimeField(auto_now_add=True)
    actioned_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='approved_leaves')
    actioned_on = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user} - {self.leave_type} ({self.start_date} to {self.end_date})"
    
    class Meta:
        ordering = ["requested_on"]

    def get_period(self):
        from leave_leisure.services import get_leave_period, get_holiday_dates_for_year
        year = self.start_date.year
        holiday_dates = get_holiday_dates_for_year(year)
        return get_leave_period(self.user, self.leave_type, self.start_date, self.end_date, holiday_dates)

    def clean(self):
        from leave_leisure.services import can_user_request_leave
        if self.status in ['pending', 'approved']:
            ok, error = can_user_request_leave(
                self.user,
                self.leave_type,
                self.start_date,
                self.end_date,
                exclude_request_id=self.pk
            )
            if not ok:
                raise ValidationError(error or "Invalid leave request.")

class LeaveSettings(models.Model):
    workdays = models.CharField(max_length=20, default="0,1,2,3,4",help_text="Comma-separated weekdays as numbers (0=Monday, ..., 6=Sunday). Default: 0,1,2,3,4 (Monday to Friday).")

    def get_workdays(self):
        return [int(x) for x in self.workdays.split(",") if x.strip().isdigit()]

    def __str__(self):
        return "Leave Settings"

    def save(self, *args, **kwargs):
        if not self.pk and LeaveSettings.objects.exists():
            raise Exception("There can be only one LeaveSettings instance.")
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Leave Settings"
        verbose_name_plural = "Leave Settings"