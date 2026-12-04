from django.db import models
from django.db.models import UniqueConstraint
from people.models import Student
from schedules.models import Schedule

class Enrollment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="enrollments")
    schedule = models.ForeignKey(Schedule, on_delete=models.PROTECT, related_name="enrollments")
    date_enrolled = models.DateField(auto_now_add=True)
    class Meta:
        constraints=[UniqueConstraint(fields=["student","schedule"], name="unique_student_schedule")]
    def __str__(self): return f"{self.student} - {self.schedule}"

# Create your models here.
