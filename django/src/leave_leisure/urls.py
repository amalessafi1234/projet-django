from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login/", views.login, name="login"),
    path("signup/", views.signup, name="signup"),
    path("forgot/", views.forgot, name="forgot"),
    path('logout/', views.logout, name='logout'),

    path("contact/", views.contact, name="contact"),
    path("home/", views.home, name="home"),

    path('requests/', views.leave_request_list, name='leave_request_list'),
    path('requests/create', views.leave_request_create, name='leave_request_create'),
    path('attendance/', views.attendance_list, name='attendance_list'),
    path('notifications/', views.notifications, name='notifications'),
    path('requests/edit/<int:pk>/', views.edit_leave_request, name='edit_leave_request'),
    path('requests/delete/<int:pk>/', views.delete_leave_request, name='delete_leave_request'),
]