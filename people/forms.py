from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import Course, Instructor, Student


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ("code", "name", "units")


class InstructorForm(forms.ModelForm):
    class Meta:
        model = Instructor
        exclude = ("active",)


class StudentForm(forms.ModelForm):
    password = forms.CharField(
        label="Student password",
        widget=forms.PasswordInput,
        help_text="The student can sign in using their student ID or email and this password.",
    )

    class Meta:
        model = Student
        exclude = ("user",)

    def clean_student_id(self):
        student_id = self.cleaned_data["student_id"]
        if get_user_model().objects.filter(username__iexact=student_id).exists():
            raise forms.ValidationError("An account already uses this student ID.")
        return student_id

    def clean_email(self):
        email = self.cleaned_data["email"]
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account already uses this email address.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        if password:
            user_model = get_user_model()
            candidate = user_model(
                username=cleaned_data.get("student_id", ""),
                email=cleaned_data.get("email", ""),
            )
            try:
                validate_password(password, user=candidate)
            except ValidationError as error:
                self.add_error("password", error)
        return cleaned_data
