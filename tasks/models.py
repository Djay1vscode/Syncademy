from django.db import models
from django.db.models import UniqueConstraint
from people.models import Instructor, Student
from schedules.models import Schedule

class Task(models.Model):
    STATUSES=(("pending","Pending"),("in_progress","In Progress"),("done","Completed"),("overdue","Overdue"))
    title=models.CharField(max_length=200)
    description=models.TextField(blank=True)
    due_datetime=models.DateTimeField()
    schedule=models.ForeignKey(Schedule,on_delete=models.PROTECT,related_name="tasks")
    instructor=models.ForeignKey(Instructor,on_delete=models.PROTECT,related_name="tasks")
    status=models.CharField(max_length=20,choices=STATUSES,default="pending")
    @classmethod
    def visible_to(cls, student):
        return cls.objects.filter(schedule__enrollments__student=student).distinct()
    def __str__(self): return self.title

class Submission(models.Model):
    STATUSES=(("submitted","Submitted"),("graded","Graded"),("missing","Missing"))
    task=models.ForeignKey(Task,on_delete=models.CASCADE,related_name="submissions")
    student=models.ForeignKey(Student,on_delete=models.CASCADE,related_name="submissions")
    submitted_at=models.DateTimeField(null=True,blank=True)
    status=models.CharField(max_length=20,choices=STATUSES,default="missing")
    class Meta:
        constraints=[UniqueConstraint(fields=["task","student"],name="unique_task_student")]

# Create your models here.
