from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import time, timedelta
from people.models import Instructor, Course, Student
from schedules.models import Schedule
from enrollment.models import Enrollment
from tasks.models import Task
from core.models import ActivityLog

class Command(BaseCommand):
    help="Seed realistic Syncademy demo data"
    def handle(self,*args,**options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin","admin@university.edu","admin123")
        instructors=[]
        for i,(fn,ln,dept) in enumerate([
            ("Maria","Santos","Computer Science"),("Juan","Reyes","Mathematics"),
            ("Ana","Lim","Computer Science"),("Carlos","Cruz","Information Systems"),
            ("Elena","Torres","Languages"),("Roberto","Diaz","Computer Science"),
            ("Martha","Gomez","Engineering"),("Leo","Villar","Mathematics")],1):
            obj,_=Instructor.objects.get_or_create(employee_id=f"E2026-{i:03}",defaults={"first_name":fn,"last_name":ln,"email":f"{fn.lower()}.{ln.lower()}@university.edu","department":dept})
            instructors.append(obj)
        courses=[]
        for code,name in [("CS201","Data Structures"),("ENG101","English Communication"),("MATH301","Discrete Mathematics"),
                          ("CS301","Software Engineering"),("CS302","Database Systems"),("MATH201","Calculus I"),
                          ("CS303","Operating Systems"),("FIL101","Filipino"),("PE101","Physical Education"),("CS302","Database Systems")]:
            obj,_=Course.objects.get_or_create(code=code,defaults={"name":name,"units":3})
            courses.append(obj)
        for i in range(40):
            irregular=i>=35
            Student.objects.get_or_create(student_id=f"2026-{i+1:04}",defaults={
                "name":["Juan dela Cruz","Maria Garcia","Carlos Santos","Ana Reyes","Miguel Torres","Rosa Mendoza",
                        "Jose Lim","Elena Cruz","Ramon Diaz","Leonor Bautista"][i%10]+(f" {i//10}" if i>=10 else ""),
                "email":f"student{i+1}@university.edu","program":"BSCS","year_level":(i%4)+1,
                "section":("A" if i%2==0 else "B"),"status":"irregular" if irregular else "regular"})
        days=tuple(range(1,8))
        schedules=[]
        for i in range(15):
            course=courses[i%len(courses)]
            sched,_=Schedule.objects.get_or_create(course=course,section=("A" if i%2==0 else "B"),
                days=[days[i%5],days[(i+2)%5]],defaults={
                    "start_time":time(7+(i%5),30 if i%2 else 0),"end_time":time(8+(i%5),30 if i%2 else 0),
                    "room":f"Room {301+i%8}",
                    "instructor":instructors[i%len(instructors)],"academic_year":"2026-2027","semester":"1st Semester","status":"active"})
            schedules.append(sched)
        students=list(Student.objects.all())
        for i,student in enumerate(students[:35]):
            Enrollment.objects.get_or_create(student=student,schedule=schedules[i%15])
        for i in range(10):
            Task.objects.get_or_create(title=["Problem Set 1: Sorting Algorithms","Lab Report: ER Diagram Design",
                "Proof Assignment: Graph Theory","System Design Document","Network Topology Report",
                "Formal Essay: Philippine Literature","OS Lab: Process Scheduling","ML Project: Classification Model",
                "Database Quiz","Calculus Problem Set"][i],defaults={
                "description":"Complete the assigned class activity and submit before the due date.",
                "due_datetime":timezone.now()+timedelta(days=i+2),"schedule":schedules[i%15],
                "instructor":instructors[i%len(instructors)],"status":["in_progress","pending","done","overdue"][i%4]})
        for i,text in enumerate(["Juan dela Cruz enrolled in CS201 Sec A","New schedule CS402 Sec A was added",
                                 "Danilo Castillo marked as irregular","Problem Set submitted by 18 students"]):
            ActivityLog.objects.get_or_create(text=text,defaults={"icon":"calendar"})
        self.stdout.write(self.style.SUCCESS("Seed data created. Demo admin: admin / admin123"))
