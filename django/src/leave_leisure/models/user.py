from django.db import models
from django.contrib.auth.models import AbstractUser
from .department import Department
from .manager import UserManager

class User(AbstractUser):
    ROLE_CHOICES = [('employee', 'Employee'), ('admin', 'Admin')]
    GENDER_CHOICES = [('M', 'Male'), ('F', 'Female')]

    gender = models.CharField(max_length=1, null=True, blank=True, choices=GENDER_CHOICES)
    date_joined_work = models.DateField(null=True, blank=True, help_text="The date the employee started working")
    role = models.CharField(max_length=8, choices=ROLE_CHOICES, default='employee')
    department = models.ForeignKey(Department, null=True, on_delete=models.SET_NULL)
    profile_picture = models.ImageField(upload_to='profile_pics/', null=True, blank=True)

    objects = UserManager() # type: ignore

    def __str__(self):
        return self.get_full_name() or self.username

    def save(self, *args, **kwargs):
        if self.role == 'employee' and not self.username and self.department and self.department.code:
            base_code = self.department.code.upper()
            count = User.objects.filter(department=self.department).exclude(pk=self.pk).count() + 1
            self.username = f"{base_code}-{count:04d}"
        super().save(*args, **kwargs)

    @property
    def attendance_rate(self):
        from leave_leisure.services import calculate_attendance_rate
        return calculate_attendance_rate(self)

    @property
    def approval_rate(self):
        from .leave import LeaveRequest
        total = LeaveRequest.objects.filter(user=self, status__in=['approved', 'rejected']).count()
        if total == 0:
            return 100.0
        approved = LeaveRequest.objects.filter(user=self, status='approved').count()
        return round((approved / total) * 100, 2)