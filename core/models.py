from django.db import models

class ActivityLog(models.Model):
    icon=models.CharField(max_length=20,default="calendar")
    text=models.CharField(max_length=255)
    created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.text

class SystemSettings(models.Model):
    academic_year=models.CharField(max_length=20,default="2026-2027")
    semester=models.CharField(max_length=30,default="1st Semester")
    institution_name=models.CharField(max_length=150,default="University of the Philippines")

# Create your models here.
