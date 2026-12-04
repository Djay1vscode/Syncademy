from django.shortcuts import render

# Create your views here.
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Count, Q
from django.db import transaction
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import SetPasswordForm
from django.db.models.deletion import ProtectedError
from django.urls import reverse
from datetime import timedelta
from people.models import Course, Instructor, Student
from schedules.models import Schedule
from enrollment.models import Enrollment
from core.models import ActivityLog, SystemSettings
from schedules.services import find_schedule_conflicts
from enrollment.services import validate_enrollment
from schedules.forms import ScheduleForm
from people.forms import CourseForm, InstructorForm, StudentForm
from tasks.models import Task
from functools import wraps

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(request,*args,**kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request,*args,**kwargs)
    return wrapped

def current_system_settings():
    return SystemSettings.objects.first() or SystemSettings()

@login_required
def dashboard(request):
    settings=current_system_settings()
    current_schedules=Schedule.objects.filter(
        status="active",
        academic_year=settings.academic_year,
        semester=settings.semester,
    )
    today_classes=current_schedules.select_related("course","instructor").order_by("start_time")
    context={"settings":settings}
    if request.user.is_staff:
        context.update({
            "students":Student.objects.count(),
            "instructors":Instructor.objects.count(),
            "schedules":current_schedules.count(),
            "enrolled":Enrollment.objects.filter(
                schedule__academic_year=settings.academic_year,
                schedule__semester=settings.semester,
            ).count(),
            "irregular":Student.objects.filter(status="irregular").count(),
            "today_classes":today_classes[:8],
            "activities":ActivityLog.objects.order_by("-created_at")[:8],
        })
    else:
        student=Student.objects.filter(user=request.user).first()
        context["student"]=student
        if student:
            today_classes=today_classes.filter(enrollments__student=student).distinct()
        else:
            today_classes=today_classes.none()
        context["today_classes"]=today_classes[:8]
    return render(request,"dashboard.html",context)

@login_required
def student_status(request):
    student=get_object_or_404(
        Student.objects.prefetch_related("enrollments__schedule__course"),
        user=request.user,
    )
    return render(request,"student_status.html",{"student":student})

@login_required
def schedule_grid(request):
    import datetime
    settings=current_system_settings()
    week=request.GET.get("week")
    try: start=datetime.date.fromisoformat(week) if week else timezone.localdate()
    except ValueError: start=timezone.localdate()
    start=start-timedelta(days=start.weekday())
    schedules=Schedule.objects.filter(
        status="active",
        academic_year=settings.academic_year,
        semester=settings.semester,
    ).select_related("course","instructor")
    if not request.user.is_staff:
        schedules=schedules.filter(enrollments__student__user=request.user).distinct()
    columns=[]
    grid_height=13*74
    for day_offset in range(7):
        date=start+timedelta(days=day_offset)
        day_number=date.isoweekday()
        events=[]
        for schedule in schedules:
            if day_number not in schedule.days:
                continue
            start_minutes=schedule.start_time.hour*60+schedule.start_time.minute
            end_minutes=schedule.end_time.hour*60+schedule.end_time.minute
            visible_start=max(start_minutes,7*60)
            visible_end=min(end_minutes,20*60)
            if visible_end <= visible_start:
                continue
            events.append({
                "schedule":schedule,
                "start":visible_start,
                "end":visible_end,
            })

        events.sort(key=lambda event:(event["start"],event["end"]))
        overlap_groups=[]
        for event in events:
            if not overlap_groups or event["start"]>=overlap_groups[-1]["end"]:
                overlap_groups.append({"end":event["end"],"events":[event]})
            else:
                overlap_groups[-1]["end"]=max(overlap_groups[-1]["end"],event["end"])
                overlap_groups[-1]["events"].append(event)

        items=[]
        for group in overlap_groups:
            lane_ends=[]
            for event in group["events"]:
                lane=next(
                    (index for index,end in enumerate(lane_ends) if end<=event["start"]),
                    None,
                )
                if lane is None:
                    lane=len(lane_ends)
                    lane_ends.append(event["end"])
                else:
                    lane_ends[lane]=event["end"]
                event["lane"]=lane
            lane_count=len(lane_ends)
            for event in group["events"]:
                items.append({
                    "schedule":event["schedule"],
                    "top":round((event["start"]-7*60)*74/60,2),
                    "height":round((event["end"]-event["start"])*74/60,2),
                    "left":round(event["lane"]*100/lane_count,2),
                    "width":round(100/lane_count,2),
                })
        columns.append({
            "date":date,
            "day_number":day_number,
            "is_today":date==timezone.localdate(),
            "schedules":items,
        })
    pending_tasks=Task.objects.filter(status__in=["pending","in_progress"])
    if not request.user.is_staff:
        pending_tasks=pending_tasks.filter(schedule__enrollments__student__user=request.user)
    context={"week_start":start,"week_end":start+timedelta(days=6),"settings":settings,
        "schedules_count":schedules.count(),
        "week_columns":columns,"time_rows":range(7,20),"grid_height":grid_height,
        "prev_week":(start-timedelta(days=7)).isoformat(),"next_week":(start+timedelta(days=7)).isoformat(),
        "pending_tasks":pending_tasks.distinct().count()}
    return render(request,"schedules/grid.html",context)

@login_required
def schedule_list(request):
    settings=current_system_settings()
    qs=Schedule.objects.filter(
        academic_year=settings.academic_year,
        semester=settings.semester,
    ).select_related("course","instructor")
    if not request.user.is_staff:
        qs=qs.filter(
            status="active",
            enrollments__student__user=request.user,
        ).distinct()
    q=request.GET.get("q")
    if q: qs=qs.filter(course__code__icontains=q)|qs.filter(course__name__icontains=q)
    page=Paginator(qs.order_by("start_time"),10).get_page(request.GET.get("page"))
    return render(request,"schedules/list.html",{
        "page":page,"q":q or "","settings":settings,
    })

@admin_required
def schedule_add(request):
    return schedule_form(request)

@admin_required
def schedule_edit(request,pk):
    return schedule_form(request,get_object_or_404(Schedule,pk=pk))

@admin_required
def schedule_delete(request,pk):
    if request.method!="POST":
        raise PermissionDenied
    schedule=get_object_or_404(Schedule,pk=pk)
    try:
        schedule.delete()
    except ProtectedError:
        messages.error(
            request,
            "This schedule cannot be removed because it has enrollments or assignments.",
        )
    else:
        messages.success(request,"Schedule removed.")
    return redirect("schedule_grid")

def schedule_form(request,instance=None):
    settings=current_system_settings()
    initial=None if instance else {
        "academic_year":settings.academic_year,
        "semester":settings.semester,
    }
    form=ScheduleForm(request.POST or None,instance=instance,initial=initial)
    warning=None
    if request.method=="POST" and form.is_valid():
        obj=form.save(commit=False); conflict=find_schedule_conflicts(obj)
        if conflict:
            names=", ".join(str(x["schedule"]) for x in conflict)
            messages.warning(request,f"Schedule conflict: {names}")
        obj.save(); messages.success(request,"Schedule saved successfully."); return redirect("schedule_grid")
    elif request.method=="POST": warning="Please correct the highlighted fields."
    return render(request,"schedules/form.html",{
        "form":form,"warning":warning,"object":instance,
    })

@admin_required
def course_list(request):
    qs=Course.objects.annotate(
        schedule_count=Count("schedules",distinct=True),
    ).prefetch_related("schedules__instructor").order_by("code")
    q=request.GET.get("q","").strip()
    if q:
        qs=qs.filter(Q(code__icontains=q)|Q(name__icontains=q))
    page=Paginator(qs,10).get_page(request.GET.get("page"))
    course_rows=[]
    for course in page.object_list:
        instructors_by_id={
            schedule.instructor_id:schedule.instructor
            for schedule in course.schedules.all()
        }
        course_rows.append({
            "course":course,
            "instructors":sorted(
                instructors_by_id.values(),
                key=lambda instructor:(instructor.last_name,instructor.first_name),
            ),
        })
    return render(request,"people/courses.html",{
        "page":page,
        "course_rows":course_rows,
        "q":q,
    })

@admin_required
def course_add(request):
    return course_form(request)

@admin_required
def course_edit(request,pk):
    return course_form(request,get_object_or_404(Course,pk=pk))

@admin_required
def course_delete(request,pk):
    if request.method!="POST":
        raise PermissionDenied
    course=get_object_or_404(Course,pk=pk)
    try:
        course.delete()
    except ProtectedError:
        messages.error(request,"This course cannot be removed while it has schedules.")
    else:
        messages.success(request,"Course removed.")
    return redirect("course_list")

def course_form(request,instance=None):
    form=CourseForm(request.POST or None,instance=instance)
    if request.method=="POST" and form.is_valid():
        form.save()
        messages.success(request,"Course saved successfully.")
        return redirect("course_list")
    return render(request,"people/form.html",{
        "form":form,
        "title":"Edit Course" if instance else "Add Course",
    })

@admin_required
def instructor_list(request):
    qs=Instructor.objects.prefetch_related("schedules").all()
    q=request.GET.get("q")
    if q: qs=qs.filter(first_name__icontains=q)|qs.filter(last_name__icontains=q)|qs.filter(department__icontains=q)
    return render(request,"people/instructors.html",{"instructors":qs,"q":q or ""})
@admin_required
def instructor_add(request):
    form=InstructorForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        form.save(); messages.success(request,"Instructor added."); return redirect("instructor_list")
    return render(request,"people/form.html",{"form":form,"title":"Add Instructor"})

@admin_required
def instructor_detail(request,pk):
    instructor=get_object_or_404(Instructor,pk=pk)
    day_names=dict(Schedule.DAYS)
    schedules=Schedule.objects.filter(instructor=instructor).select_related(
        "course"
    ).order_by("start_time","course__code","section")
    schedule_rows=[
        {
            "schedule":schedule,
            "days":", ".join(day_names[day] for day in schedule.days),
        }
        for schedule in schedules
    ]
    return render(request,"people/instructor_detail.html",{
        "instructor":instructor,
        "schedule_rows":schedule_rows,
    })

@admin_required
def student_list(request):
    qs=Student.objects.prefetch_related("enrollments").all()
    q=request.GET.get("q")
    if q: qs=qs.filter(name__icontains=q)|qs.filter(student_id__icontains=q)
    return render(request,"people/students.html",{"students":Paginator(qs,10).get_page(request.GET.get("page")),"q":q or ""})
@admin_required
def student_add(request):
    form=StudentForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        with transaction.atomic():
            student=form.save(commit=False)
            names=student.name.split(maxsplit=1)
            user=get_user_model().objects.create_user(
                username=student.student_id,
                email=student.email,
                password=form.cleaned_data["password"],
                first_name=names[0],
                last_name=names[1] if len(names)>1 else "",
            )
            student.user=user
            student.save()
        messages.success(request,"Student added. They can sign in with their student ID or email.")
        return redirect("student_list")
    return render(request,"people/form.html",{"form":form,"title":"Add Student"})
@admin_required
def student_detail(request,pk):
    student=get_object_or_404(Student.objects.prefetch_related("enrollments__schedule__course"),pk=pk)
    password_form=None
    if student.user_id:
        password_form=SetPasswordForm(student.user,request.POST if request.method=="POST" else None)
        if request.method=="POST" and "reset_password" in request.POST:
            if password_form.is_valid():
                password_form.save()
                messages.success(request,"Student password updated.")
                return redirect("student_detail",pk=student.pk)
    return render(request,"people/student_detail.html",{
        "student":student,
        "password_form":password_form,
    })

@admin_required
def enrollment(request):
    from django import forms
    class EnrollmentForm(forms.Form):
        student=forms.ModelChoiceField(queryset=Student.objects.order_by("name"))
        schedule=forms.ModelChoiceField(queryset=Schedule.objects.filter(status="active").select_related("course"))
    selected_student_id=request.GET.get("student","")
    selected_student=(
        Student.objects.filter(pk=selected_student_id).first()
        if selected_student_id.isdecimal()
        else None
    )
    if request.method=="POST" and request.POST.get("action")=="unenroll":
        student_id=request.POST.get("student","")
        selected_student=(
            Student.objects.filter(pk=student_id).first()
            if student_id.isdecimal()
            else None
        )
        enrollment_id=request.POST.get("enrollment","")
        enrollment_row=Enrollment.objects.filter(
            pk=enrollment_id,
            student=selected_student,
        ).first() if selected_student and enrollment_id.isdecimal() else None
        if enrollment_row:
            enrollment_row.delete()
            messages.success(request,f"{selected_student.name} was unenrolled from the selected course.")
        elif selected_student:
            messages.error(request,"The selected student is not enrolled in that course.")
        else:
            messages.error(request,"Select a valid student to unenroll.")
        if selected_student:
            return redirect(f"{reverse('enrollment')}?student={selected_student.pk}")
        return redirect("enrollment")
    form=EnrollmentForm(
        request.POST or None,
        initial={"student":selected_student} if selected_student else None,
    )
    if request.method=="POST" and form.is_valid():
        try:
            validate_enrollment(form.cleaned_data["student"],form.cleaned_data["schedule"])
            Enrollment.objects.create(**form.cleaned_data); messages.success(request,"Student enrolled successfully.")
            return redirect("enrollment")
        except Exception as exc: messages.error(request,str(exc))
    rows=Enrollment.objects.select_related("student","schedule","schedule__course")
    if selected_student:
        rows=rows.filter(student=selected_student)
    else:
        rows=rows[:20]
    return render(request,"enrollment.html",{
        "form":form,
        "enrollments":rows,
        "selected_student":selected_student,
        "students":Student.objects.order_by("name"),
    })

@admin_required
def irregular(request):
    students=Student.objects.filter(status="irregular")
    schedules=Schedule.objects.filter(status="active").select_related("course","instructor")
    return render(request,"irregular.html",{"students":students,"schedules":schedules})

@login_required
def tasks(request):
    qs=Task.objects.select_related("schedule","schedule__course","instructor").all()
    if not request.user.is_staff:
        student=Student.objects.filter(user=request.user).first()
        qs=Task.visible_to(student) if student else Task.objects.none()
        qs=qs.select_related("schedule","schedule__course","instructor")
    status=request.GET.get("status")
    if status: qs=qs.filter(status=status)
    return render(request,"tasks.html",{"tasks":qs,"status":status or "all"})

@admin_required
def task_add(request):
    from django import forms

    class TaskForm(forms.ModelForm):
        class Meta:
            model = Task
            fields = ("title", "description", "due_datetime", "schedule", "instructor", "status")
            widgets = {
                "due_datetime": forms.DateTimeInput(
                    format="%Y-%m-%dT%H:%M",
                    attrs={"type": "datetime-local"},
                )
            }

    form = TaskForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Assignment added successfully.")
        return redirect("tasks")
    return render(request, "tasks/form.html", {"form": form, "title": "Add Assignment"})

@admin_required
def reports(request):
    rows=Schedule.objects.select_related("course").annotate(enrolled_count=Count("enrollments"))
    return render(request,"reports.html",{"rows":rows})
@admin_required
def settings_view(request):
    obj=SystemSettings.objects.first() or SystemSettings()
    if request.method=="POST":
        obj.academic_year=request.POST.get("academic_year",obj.academic_year)
        obj.semester=request.POST.get("semester",obj.semester)
        obj.institution_name=request.POST.get("institution_name",obj.institution_name)
        obj.save()
        messages.success(request,"Settings saved.")
        return redirect("settings")
    return render(request,"settings.html",{"settings":obj})
