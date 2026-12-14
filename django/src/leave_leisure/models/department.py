from django.db import models

class Department(models.Model):
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=4, unique=True)
    description = models.TextField()

    def __str__(self):
        return self.name