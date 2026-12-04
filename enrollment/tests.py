from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

# Create your tests here.
from django.test import TestCase
from django.core.exceptions import ValidationError
from datetime import time
from people.models import Instructor,Course,Student
from schedules.models import Schedule
from enrollment.models import Enrollment
from enrollment.services import validate_enrollment

class EnrollmentRuleTests(TestCase):
    def setUp(self):
        inst=Instructor.objects.create(employee_id="EMP2",first_name="I",last_name="N",email="i@example.com",department="CS")
        self.course=Course.objects.create(code="CS101",name="Course",units=3)
        self.schedule=Schedule.objects.create(course=self.course,section="A",days=[1],start_time=time(8),end_time=time(10),room="101",instructor=inst)
        self.student=Student.objects.create(student_id="S1",name="Student",email="s@example.com",program="BSCS",year_level=1,section="A")
    def test_duplicate_enrollment_blocked(self):
        Enrollment.objects.create(student=self.student,schedule=self.schedule)
        with self.assertRaises(ValidationError): validate_enrollment(self.student,self.schedule)
    def test_overlapping_enrollment_blocked(self):
        Enrollment.objects.create(student=self.student,schedule=self.schedule)
        inst=self.schedule.instructor
        other=Schedule.objects.create(course=Course.objects.create(code="CS199",name="Overlap",units=3),
                                      section="B",days=[1],start_time=time(9),end_time=time(11),
                                      room="102",instructor=inst)
        with self.assertRaises(ValidationError): validate_enrollment(self.student,other)

    def test_selected_student_can_be_unenrolled_without_affecting_others(self):
        admin=User.objects.create_user(username="enrollment-admin",password="test-password",is_staff=True)
        other_student=Student.objects.create(
            student_id="S2",name="Other Student",email="other@example.com",
            program="BSCS",year_level=1,section="A",
        )
        selected_enrollment=Enrollment.objects.create(
            student=self.student,schedule=self.schedule,
        )
        other_enrollment=Enrollment.objects.create(
            student=other_student,schedule=self.schedule,
        )
        self.client.force_login(admin)

        response=self.client.get(reverse("enrollment"),{"student":self.student.pk})

        self.assertContains(response,self.student.name)
        self.assertNotContains(response,f"<td>{other_student.name}</td>")
        self.assertContains(response,"Unenroll")
        response=self.client.post(reverse("enrollment"),{
            "action":"unenroll",
            "student":self.student.pk,
            "enrollment":selected_enrollment.pk,
        })

        self.assertRedirects(
            response,
            f"{reverse('enrollment')}?student={self.student.pk}",
        )
        self.assertFalse(Enrollment.objects.filter(pk=selected_enrollment.pk).exists())
        self.assertTrue(Enrollment.objects.filter(pk=other_enrollment.pk).exists())
