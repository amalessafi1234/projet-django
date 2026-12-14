from django.db import models
from .user import User

class Absence(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='absences'
    )
    date = models.DateField()
    reason = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['date']

    def __str__(self):
        return f"{self.user.get_full_name()} absent on {self.date}"