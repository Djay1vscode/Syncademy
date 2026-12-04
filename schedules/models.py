from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from people.models import Course, Instructor

def validate_days(value):
    if not isinstance(value, list) or any(
        type(day) is not int or day < 1 or day > 7 for day in value
    ):
        raise ValidationError("Enter day numbers from 1 to 7.")
    if len(value) != len(set(value)):
        raise ValidationError("A day can only be listed once.")


class Schedule(models.Model):
    DAYS = ((1,"Monday"),(2,"Tuesday"),(3,"Wednesday"),(4,"Thursday"),(5,"Friday"),(6,"Saturday"),(7,"Sunday"))
    STATUSES = (("active","Active"),("cancelled","Cancelled"),("draft","Draft"))
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="schedules")
    section = models.CharField(max_length=20)
    days = models.JSONField(default=list, validators=[validate_days])
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.CharField(max_length=30)
    instructor = models.ForeignKey(Instructor, on_delete=models.PROTECT, related_name="schedules")
    title_color = models.CharField(
        max_length=7,
        default="#10e7b7",
        validators=[RegexValidator(r"^#[0-9A-Fa-f]{6}$", "Enter a HEX color such as #10e7b7.")],
    )
    academic_year = models.CharField(max_length=20, default="2026-2027")
    semester = models.CharField(max_length=30, default="1st Semester")
    status = models.CharField(max_length=20, choices=STATUSES, default="active")

    def clean(self):
        super().clean()
        if self.end_time and self.start_time and self.end_time <= self.start_time:
            raise ValidationError({"end_time":"End time must be after start time."})
        if self.status == "active" and self.pk:
            from .services import find_schedule_conflicts
            conflicts = find_schedule_conflicts(self)
            if conflicts:
                names = ", ".join(str(item["schedule"]) for item in conflicts)
                raise ValidationError({"__all__": f"Conflict with: {names}."})

    def __str__(self): return f"{self.course.code} - Sec {self.section}"

# Create your models here.
