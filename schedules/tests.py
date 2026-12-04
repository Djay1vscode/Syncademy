from django.test import TestCase
from django.forms import SelectMultiple

# Create your tests here.
from django.test import TestCase
from datetime import time
from people.models import Instructor, Course
from schedules.models import Schedule
from schedules.services import find_schedule_conflicts
from schedules.forms import ScheduleForm

class ScheduleConflictTests(TestCase):
    def setUp(self):
        self.instructor=Instructor.objects.create(employee_id="EMP1",first_name="Test",last_name="Teacher",email="t@example.com",department="CS")
        self.course=Course.objects.create(code="CS100",name="Test Course",units=3)
        Schedule.objects.create(course=self.course,section="A",days=[1,3],start_time=time(8),end_time=time(10),
                                room="101",instructor=self.instructor,academic_year="2026-2027",semester="1st Semester")
    def test_conflicting_instructor_and_time(self):
        candidate=Schedule(course=self.course,section="B",days=[3],start_time=time(9),end_time=time(11),
                           room="102",instructor=self.instructor,academic_year="2026-2027",semester="1st Semester")
        self.assertTrue(find_schedule_conflicts(candidate))

    def test_days_form_uses_weekday_choices_and_cleans_multiple_selection(self):
        valid_form = ScheduleForm(data={
            "course": self.course.pk, "section": "B", "days": ["1", "2", "3"],
            "start_time": "10:00", "end_time": "11:00", "room": "102",
            "instructor": self.instructor.pk, "academic_year": "2026-2027",
            "semester": "1st Semester", "status": "draft", "title_color": "#58a8ff",
        })
        self.assertTrue(valid_form.is_valid(), valid_form.errors)
        self.assertEqual(valid_form.cleaned_data["days"], [1, 2, 3])
        self.assertEqual(valid_form.cleaned_data["title_color"], "#58a8ff")
        self.assertEqual(
            [label for _value, label in valid_form.fields["days"].choices],
            ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        )
        self.assertIsInstance(valid_form.fields["days"].widget, SelectMultiple)

        invalid_form = ScheduleForm(data={
            "course": self.course.pk, "section": "B", "days": ["1", "8"],
            "start_time": "10:00", "end_time": "11:00", "room": "102",
            "instructor": self.instructor.pk, "academic_year": "2026-2027",
            "semester": "1st Semester", "status": "draft", "title_color": "blue",
        })
        self.assertFalse(invalid_form.is_valid())
