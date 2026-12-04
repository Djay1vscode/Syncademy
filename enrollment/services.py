from django.core.exceptions import ValidationError

def validate_enrollment(student, schedule):
    from enrollment.models import Enrollment
    if Enrollment.objects.filter(student=student, schedule=schedule).exists():
        raise ValidationError("This student is already enrolled in this schedule.")
    if Enrollment.objects.filter(
        student=student,
        schedule__course=schedule.course,
        schedule__academic_year=schedule.academic_year,
        schedule__semester=schedule.semester,
    ).exists():
        raise ValidationError("The student is already enrolled in another schedule for this course and term.")
    for item in Enrollment.objects.filter(student=student).select_related("schedule"):
        other = item.schedule
        shared = set(schedule.days) & set(other.days)
        if shared and schedule.start_time < other.end_time and schedule.end_time > other.start_time:
            raise ValidationError(f"Schedule overlaps with {other.course.code} - Sec {other.section}.")
