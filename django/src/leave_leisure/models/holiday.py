from django.db import models

class Holiday(models.Model):
    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    is_recurring = models.BooleanField(default=False)

    def __str__(self):
        if self.start_date == self.end_date:
            return f"{self.name} ({self.start_date})"
        else:
            return f"{self.name} ({self.start_date} to {self.end_date})"

    class Meta:
        ordering = ['start_date']