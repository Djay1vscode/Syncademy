from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

# Create your tests here.
from django.test import TestCase
from datetime import time
from django.utils import timezone
from people.models import Instructor,Course,Student
from schedules.models import Schedule
from enrollment.models import Enrollment
from tasks.models import Task

class TaskVisibilityTests(TestCase):
    def test_visible_to_enrolled_student(self):
        inst=Instructor.objects.create(employee_id="EMP3",first_name="I",last_name="N",email="ii@example.com",department="CS")
        course=Course.objects.create(code="CS102",name="Course",units=3)
        schedule=Schedule.objects.create(course=course,section="A",days=[1],start_time=time(8),end_time=time(10),room="101",instructor=inst)
        student=Student.objects.create(student_id="S2",name="Student",email="ss@example.com",program="BSCS",year_level=1,section="A")
        task=Task.objects.create(title="Task",due_datetime=timezone.now(),schedule=schedule,instructor=inst)
        Enrollment.objects.create(student=student,schedule=schedule)
        self.assertIn(task,Task.visible_to(student))

    def test_add_assignment_page_and_submission(self):
        instructor=Instructor.objects.create(employee_id="EMP4",first_name="A",last_name="B",email="ab@example.com",department="CS")
        course=Course.objects.create(code="CS103",name="Course",units=3)
        schedule=Schedule.objects.create(course=course,section="A",days=[1],start_time=time(8),end_time=time(10),room="101",instructor=instructor)
        self.client.force_login(User.objects.create_user(
            username="admin",password="test-password",is_staff=True,
        ))

        response=self.client.get(reverse("task_add"))
        self.assertEqual(response.status_code,200)

        response=self.client.post(reverse("task_add"),{
            "title":"New assignment","description":"Details","due_datetime":"2026-12-10T12:00",
            "schedule":schedule.pk,"instructor":instructor.pk,"status":"pending",
        })
        self.assertRedirects(response,reverse("tasks"))
        self.assertTrue(Task.objects.filter(title="New assignment").exists())

    def test_selected_status_tab_is_active(self):
        self.client.force_login(User.objects.create_user(
            username="tabs",password="test-password",is_staff=True,
        ))
        for status in ("pending","in_progress","done"):
            with self.subTest(status=status):
                response=self.client.get(reverse("tasks"),{"status":status})
                self.assertEqual(response.status_code,200)
                self.assertContains(response,f'href="?status={status}" aria-current="page"')
