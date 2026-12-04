from django.db import models
from django.conf import settings

class Instructor(models.Model):
    employee_id = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    email = models.EmailField(unique=True)
    contact = models.CharField(max_length=30, blank=True)
    department = models.CharField(max_length=100)
    active = models.BooleanField(default=True)
    def __str__(self): return f"{self.first_name} {self.last_name}"
    @property
    def initials(self):
        return "".join(p[0] for p in (self.first_name, self.last_name)).upper()

class Course(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    units = models.PositiveSmallIntegerField(default=3)
    def __str__(self): return f"{self.code} - {self.name}"

class Student(models.Model):
    YEAR_LEVELS = tuple((level, str(level)) for level in range(1, 7))
    student_id = models.CharField(max_length=20, unique=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profile",
    )
    name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    program = models.CharField(max_length=100)
    department = models.CharField(max_length=100, blank=True)
    year_level = models.PositiveSmallIntegerField(choices=YEAR_LEVELS)
    section = models.CharField(max_length=20)
    status = models.CharField(
        max_length=20,
        choices=(("regular", "Regular"), ("irregular", "Irregular")),
        default="regular",
    )
    def __str__(self): return self.name
    @property
    def initials(self):
        return "".join(p[0] for p in self.name.split()[:2]).upper()

# Create your models here.
