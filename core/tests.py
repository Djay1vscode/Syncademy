import os
from datetime import time
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from enrollment.models import Enrollment
from core.models import SystemSettings
from people.models import Course, Instructor, Student
from schedules.models import Schedule
from tasks.models import Task


class ScheduleGridDisplayTests(TestCase):
    def test_multi_hour_schedule_renders_as_one_badge(self):
        user=User.objects.create_user(username="admin",password="test-password",is_staff=True)
        instructor=Instructor.objects.create(
            employee_id="GRID1",first_name="Grid",last_name="Teacher",
            email="grid@example.com",department="CS",
        )
        course=Course.objects.create(code="GRID101",name="Grid Course",units=3)
        first_schedule=Schedule.objects.create(
            course=course,section="A",days=[1],start_time=time(8),
            end_time=time(10),room="201",instructor=instructor,
            academic_year="2026-2027",semester="1st Semester",
        )
        Schedule.objects.create(
            course=course,section="B",days=[1],start_time=time(8,30),
            end_time=time(9,30),room="202",instructor=instructor,
            title_color="#58a8ff",
            academic_year="2026-2027",semester="1st Semester",
        )
        self.client.force_login(user)

        response=self.client.get(reverse("schedule_grid"),{"week":"2026-12-07"})

        self.assertEqual(response.status_code,200)
        content=response.content.decode()
        self.assertEqual(content.count('class="class-badge"'),2)
        self.assertIn("left:calc(0.0% + 3px);width:calc(50.0% - 6px)",content)
        self.assertIn("left:calc(50.0% + 3px);width:calc(50.0% - 6px)",content)
        self.assertIn('style="color:#58a8ff"',content)
        self.assertIn(
            f'href="{reverse("schedule_edit",args=[first_schedule.pk])}"',
            content,
        )
        response=self.client.post(reverse("schedule_delete",args=[first_schedule.pk]))
        self.assertRedirects(response,reverse("schedule_grid"))
        self.assertFalse(Schedule.objects.filter(pk=first_schedule.pk).exists())


class StudentAccountTests(TestCase):
    def test_student_dashboard_hides_admin_metrics_and_status_shows_profile(self):
        user=User.objects.create_user(username="status-user",password="test-password")
        student=Student.objects.create(
            user=user,student_id="2026-0102",name="Status Student",
            email="status@example.com",program="BSCS",department="Computing",
            year_level=2,section="A",
        )
        instructor=Instructor.objects.create(
            employee_id="STATUS1",first_name="Status",last_name="Teacher",
            email="status.teacher@example.com",department="Computing",
        )
        course=Course.objects.create(code="CS201",name="Data Structures",units=3)
        schedule=Schedule.objects.create(
            course=course,section="A",days=[1],start_time=time(8),end_time=time(9),
            room="201",instructor=instructor,
        )
        Enrollment.objects.create(student=student,schedule=schedule)
        self.client.force_login(user)

        dashboard=self.client.get(reverse("dashboard"))
        status=self.client.get(reverse("student_status"))

        for label in ("Total Students","Enrolled Students","Irregular Students","Overall Enrollment"):
            self.assertNotContains(dashboard,label)
        self.assertContains(dashboard,reverse("student_status"))
        for value in (student.name,student.student_id,"Computing","CS201","Data Structures","2","A"):
            self.assertContains(status,value)
        self.assertContains(status,"Regular")

        student.status="irregular"
        student.save(update_fields=["status"])
        status=self.client.get(reverse("student_status"))
        self.assertContains(status,"Multiple Sections")

    def test_current_semester_is_used_by_dashboard_and_schedule_views(self):
        admin=User.objects.create_user(username="term-admin",password="test-password",is_staff=True)
        settings=SystemSettings.objects.create(
            academic_year="2027-2028",semester="2nd Semester",
        )
        self.client.force_login(admin)

        dashboard=self.client.get(reverse("dashboard"))
        grid=self.client.get(reverse("schedule_grid"))
        schedule_form=self.client.get(reverse("schedule_add"))

        self.assertContains(dashboard,"AY 2027-2028 · 2nd Semester")
        self.assertContains(grid,"AY 2027-2028 2nd Semester")
        self.assertContains(schedule_form,'value="2027-2028"')
        self.assertContains(schedule_form,'value="2nd Semester"')

        response=self.client.post(reverse("settings"),{
            "academic_year":"2028-2029",
            "semester":"Summer",
            "institution_name":settings.institution_name,
        })
        self.assertRedirects(response,reverse("settings"))
        self.assertContains(self.client.get(reverse("dashboard")),"AY 2028-2029 · Summer")

    def test_student_password_creates_account_that_can_sign_in_by_email(self):
        self.client.force_login(User.objects.create_user(
            username="admin",password="test-password",is_staff=True,
        ))
        password="StuDent!Strong-2026"
        response=self.client.post(reverse("student_add"),{
            "student_id":"2026-0900",
            "name":"New Student",
            "email":"new.student@university.edu",
            "program":"BSCS",
            "year_level":"3",
            "section":"A",
            "status":"irregular",
            "password":password,
        })
        self.assertRedirects(response,reverse("student_list"))

        student_user=User.objects.get(username="2026-0900")
        self.assertTrue(student_user.check_password(password))
        self.client.logout()
        login_response=self.client.post(reverse("login"),{
            "username":"new.student@university.edu",
            "password":password,
        })
        self.assertRedirects(login_response,reverse("dashboard"))

    def test_student_sidebar_shows_profile_and_hides_admin_links(self):
        user=User.objects.create_user(
            username="2026-0999",email="student.account@example.com",password="test-password",
        )
        student=Student.objects.create(
            user=user,student_id="2026-0999",name="Taylor Student",
            email="student.account@example.com",program="BSCS",year_level=2,section="A",
        )
        self.client.force_login(user)

        response=self.client.get(reverse("dashboard"))

        self.assertContains(response,student.name)
        for url_name in (
            "course_list","instructor_list","student_list","irregular","enrollment","reports","settings",
        ):
            self.assertNotContains(response,f'href="{reverse(url_name)}"')

    def test_student_detail_shows_username_and_allows_secure_password_reset(self):
        admin=User.objects.create_user(username="admin",password="test-password",is_staff=True)
        student_user=User.objects.create_user(
            username="2026-0997",email="password.student@example.com",password="old-password",
        )
        student=Student.objects.create(
            user=student_user,student_id="2026-0997",name="Password Student",
            email="password.student@example.com",program="BSCS",year_level=2,section="A",
        )
        self.client.force_login(admin)

        response=self.client.get(reverse("student_detail",args=[student.pk]))
        self.assertContains(response,student_user.username)
        self.assertContains(response,"Hidden for security")
        self.assertNotContains(response,student_user.password)

        new_password="New!Strong-password-2026"
        response=self.client.post(reverse("student_detail",args=[student.pk]),{
            "new_password1":new_password,
            "new_password2":new_password,
            "reset_password":"1",
        })
        self.assertRedirects(response,reverse("student_detail",args=[student.pk]))
        student_user.refresh_from_db()
        self.assertTrue(student_user.check_password(new_password))

    def test_student_cannot_open_admin_only_pages_directly(self):
        user=User.objects.create_user(
            username="2026-0998",email="another.student@example.com",password="test-password",
        )
        student=Student.objects.create(
            user=user,student_id="2026-0998",name="Another Student",
            email="another.student@example.com",program="BSCS",year_level=2,section="A",
        )
        self.client.force_login(user)

        urls=(
            reverse("instructor_list"),
            reverse("course_list"),
            reverse("course_add"),
            reverse("instructor_detail",args=[1]),
            reverse("student_list"),
            reverse("student_detail",args=[student.pk]),
            reverse("irregular"),
            reverse("enrollment"),
            reverse("reports"),
            reverse("schedule_add"),
            reverse("task_add"),
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code,403)
        self.assertEqual(self.client.post(reverse("schedule_add"),{}).status_code,403)
        self.assertEqual(self.client.post(reverse("task_add"),{}).status_code,403)

    def test_student_sees_only_enrolled_schedules_and_tasks(self):
        student_user=User.objects.create_user(username="enrolled",password="test-password")
        student=Student.objects.create(
            user=student_user,student_id="2026-0101",name="Enrolled Student",
            email="enrolled@example.com",program="BSCS",year_level=1,section="A",
        )
        instructor=Instructor.objects.create(
            employee_id="OWN1",first_name="Own",last_name="Teacher",
            email="own@example.com",department="CS",
        )
        course=Course.objects.create(code="OWN101",name="Own Course",units=3)
        own_schedule=Schedule.objects.create(
            course=course,section="A",days=[1],start_time=time(8),end_time=time(9),
            room="101",instructor=instructor,
        )
        other_schedule=Schedule.objects.create(
            course=course,section="B",days=[2],start_time=time(9),end_time=time(10),
            room="102",instructor=instructor,
        )
        Enrollment.objects.create(student=student,schedule=own_schedule)
        own_task=Task.objects.create(
            title="Own assignment",due_datetime=timezone.now(),schedule=own_schedule,instructor=instructor,
        )
        Task.objects.create(
            title="Other assignment",due_datetime=timezone.now(),schedule=other_schedule,instructor=instructor,
        )
        self.client.force_login(student_user)

        schedule_response=self.client.get(reverse("schedule_grid"),{"week":"2026-12-07"})
        list_response=self.client.get(reverse("schedule_list"))
        tasks_response=self.client.get(reverse("tasks"))

        self.assertContains(schedule_response,"OWN101")
        self.assertNotContains(schedule_response,"Sec B")
        self.assertNotContains(schedule_response,reverse("schedule_add"))
        self.assertContains(list_response,"OWN101")
        self.assertNotContains(list_response,"Sec B")
        self.assertContains(tasks_response,own_task.title)
        self.assertNotContains(tasks_response,"Other assignment")
        self.assertNotContains(tasks_response,reverse("task_add"))


class BootstrapAdminCommandTests(TestCase):
    def test_creates_superuser_from_environment_password(self):
        with patch.dict(
            os.environ,
            {
                "DJANGO_SUPERUSER_USERNAME": "admin",
                "DJANGO_SUPERUSER_EMAIL": "admin@example.com",
                "DJANGO_SUPERUSER_PASSWORD": "A-unique-bootstrap-password-734",
            },
        ) as environment:
            environment.pop("DJANGO_SUPERUSER_RESET_PASSWORD", None)
            call_command("bootstrap_admin")

        admin = User.objects.get(username="admin")
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password("A-unique-bootstrap-password-734"))

    def test_existing_superuser_is_not_reset(self):
        admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="Existing-password-123",
        )
        original_password = admin.password

        with patch.dict(
            os.environ,
            {"DJANGO_SUPERUSER_PASSWORD": "Another-valid-password-456"},
        ) as environment:
            environment.pop("DJANGO_SUPERUSER_RESET_PASSWORD", None)
            call_command("bootstrap_admin")

        admin.refresh_from_db()
        self.assertEqual(admin.password, original_password)

    def test_reset_secret_changes_existing_superuser_password(self):
        admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="Existing-password-123",
        )

        with patch.dict(
            os.environ,
            {
                "DJANGO_SUPERUSER_PASSWORD": "Initial-valid-password-456",
                "DJANGO_SUPERUSER_RESET_PASSWORD": "New-valid-password-789",
            },
        ):
            call_command("bootstrap_admin")

        admin.refresh_from_db()
        self.assertTrue(admin.check_password("New-valid-password-789"))

    def test_existing_non_superuser_username_is_rejected(self):
        User.objects.create_user(username="admin", password="ordinary-user-pass")

        with patch.dict(
            os.environ,
            {"DJANGO_SUPERUSER_PASSWORD": "A-unique-bootstrap-password-734"},
        ) as environment:
            environment.pop("DJANGO_SUPERUSER_RESET_PASSWORD", None)
            with self.assertRaises(CommandError):
                call_command("bootstrap_admin")

    def test_missing_password_skips_bootstrap(self):
        with patch.dict(os.environ):
            os.environ.pop("DJANGO_SUPERUSER_PASSWORD", None)
            os.environ.pop("DJANGO_SUPERUSER_RESET_PASSWORD", None)
            call_command("bootstrap_admin")

        self.assertFalse(User.objects.filter(username="admin").exists())

    def test_weak_reset_password_is_rejected(self):
        with patch.dict(
            os.environ,
            {"DJANGO_SUPERUSER_RESET_PASSWORD": "admin123"},
        ) as environment:
            environment.pop("DJANGO_SUPERUSER_PASSWORD", None)
            with self.assertRaises(CommandError):
                call_command("bootstrap_admin")

        self.assertFalse(User.objects.filter(username="admin").exists())


class CourseDashboardTests(TestCase):
    def setUp(self):
        admin=User.objects.create_user(
            username="course-admin",password="test-password",is_staff=True,
        )
        self.client.force_login(admin)

    def test_course_can_be_added_and_assigned_to_instructor_by_schedule(self):
        response=self.client.post(reverse("course_add"),{
            "code":"CS401",
            "name":"Distributed Systems",
            "units":"3",
        })
        self.assertRedirects(response,reverse("course_list"))
        course=Course.objects.get(code="CS401")
        instructor=Instructor.objects.create(
            employee_id="COURSE1",first_name="Ada",last_name="Lovelace",
            email="ada.course@example.com",department="Computer Science",
        )

        schedule_form=self.client.get(reverse("schedule_add"))
        self.assertContains(schedule_form,f'value="{course.pk}"')
        self.assertContains(schedule_form,str(instructor))
        response=self.client.post(reverse("schedule_add"),{
            "course":str(course.pk),
            "section":"A",
            "days":["1","3"],
            "start_time":"08:00",
            "end_time":"09:00",
            "room":"401",
            "instructor":str(instructor.pk),
            "title_color":"#10e7b7",
            "academic_year":"2026-2027",
            "semester":"1st Semester",
            "status":"active",
        })
        self.assertRedirects(response,reverse("schedule_grid"))
        self.assertTrue(
            Schedule.objects.filter(course=course,instructor=instructor).exists()
        )

        dashboard=self.client.get(reverse("course_list"))
        self.assertContains(dashboard,course.code)
        self.assertContains(dashboard,str(instructor))
        self.assertContains(dashboard,"Distributed Systems")

    def test_course_with_schedule_cannot_be_deleted(self):
        course=Course.objects.create(code="CS402",name="Cloud Systems",units=3)
        instructor=Instructor.objects.create(
            employee_id="COURSE2",first_name="Grace",last_name="Hopper",
            email="grace.course@example.com",department="Computer Science",
        )
        Schedule.objects.create(
            course=course,section="A",days=[1],start_time=time(8),end_time=time(9),
            room="402",instructor=instructor,
        )

        response=self.client.post(
            reverse("course_delete",args=[course.pk]),
            follow=True,
        )

        self.assertTrue(Course.objects.filter(pk=course.pk).exists())
        self.assertContains(response,"cannot be removed while it has schedules")


class InstructorProfileTests(TestCase):
    def test_admin_can_view_instructor_profile_and_assigned_schedules(self):
        admin=User.objects.create_user(
            username="instructor-admin",password="test-password",is_staff=True,
        )
        instructor=Instructor.objects.create(
            employee_id="PROFILE1",first_name="Katherine",last_name="Johnson",
            email="katherine.profile@example.com",contact="555-0101",
            department="Mathematics",
        )
        course=Course.objects.create(code="MATH401",name="Orbital Mechanics",units=3)
        Schedule.objects.create(
            course=course,section="B",days=[1,3],start_time=time(10),end_time=time(11),
            room="Math 101",instructor=instructor,
        )
        self.client.force_login(admin)

        list_response=self.client.get(reverse("instructor_list"))
        profile_response=self.client.get(
            reverse("instructor_detail",args=[instructor.pk])
        )

        self.assertContains(
            list_response,
            f'href="{reverse("instructor_detail",args=[instructor.pk])}"',
        )
        for value in (
            instructor.employee_id,
            instructor.email,
            instructor.contact,
            course.code,
            course.name,
            "Monday, Wednesday",
            "Math 101",
        ):
            self.assertContains(profile_response,value)
