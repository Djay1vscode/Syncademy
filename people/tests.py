from django.test import TestCase

# Create your tests here.
from django.test import SimpleTestCase
from .forms import InstructorForm, StudentForm


class DashboardFormTests(SimpleTestCase):
    def test_instructor_form_hides_active_checkbox(self):
        self.assertNotIn("active", InstructorForm().fields)

    def test_student_form_limits_year_and_uses_regular_status(self):
        form = StudentForm()
        self.assertEqual(
            [value for value, _label in form.fields["year_level"].choices],
            ["", 1, 2, 3, 4, 5, 6],
        )
        self.assertEqual(
            [value for value, _label in form.fields["status"].choices],
            ["regular", "irregular"],
        )
        self.assertNotIn("is_irregular", form.fields)
