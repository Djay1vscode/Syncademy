from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns=[
    path("login/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("student-status/", views.student_status, name="student_status"),
    path("schedules/", views.schedule_grid, name="schedule_grid"),
    path("schedules/list/", views.schedule_list, name="schedule_list"),
    path("schedules/add/", views.schedule_add, name="schedule_add"),
    path("schedules/<int:pk>/edit/", views.schedule_edit, name="schedule_edit"),
    path("schedules/<int:pk>/delete/", views.schedule_delete, name="schedule_delete"),
    path("instructors/", views.instructor_list, name="instructor_list"),
    path("instructors/add/", views.instructor_add, name="instructor_add"),
    path("students/", views.student_list, name="student_list"),
    path("students/add/", views.student_add, name="student_add"),
    path("students/<int:pk>/", views.student_detail, name="student_detail"),
    path("enrollment/", views.enrollment, name="enrollment"),
    path("irregular/", views.irregular, name="irregular"),
    path("tasks/", views.tasks, name="tasks"),
    path("tasks/add/", views.task_add, name="task_add"),
    path("reports/", views.reports, name="reports"),
    path("settings/", views.settings_view, name="settings"),
]
