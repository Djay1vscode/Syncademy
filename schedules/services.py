def find_schedule_conflicts(schedule):
    if not all((schedule.start_time, schedule.end_time, schedule.days)):
        return []
    conflicts = []
    from .models import Schedule
    qs = Schedule.objects.filter(
        academic_year=schedule.academic_year,
        semester=schedule.semester,
        status="active",
    ).exclude(pk=schedule.pk)
    for other in qs:
        shared = set(schedule.days) & set(other.days)
        if not shared:
            continue
        overlaps = schedule.start_time < other.end_time and schedule.end_time > other.start_time
        if overlaps and (schedule.instructor_id == other.instructor_id or schedule.room == other.room):
            resource = "instructor" if schedule.instructor_id == other.instructor_id else "room"
            conflicts.append({"schedule": other, "resource": resource, "days": sorted(shared)})
    return conflicts

