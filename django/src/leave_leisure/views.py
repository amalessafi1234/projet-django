from django.shortcuts import render, HttpResponse, get_object_or_404, redirect
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from leave_leisure.models import User, LeaveBalance, LeaveRequest, Absence, Holiday, LeaveType, Department
from leave_leisure.forms.request_forms import LeaveRequestForm

# Create your views here.

def index(request):
    if request.user.is_authenticated:
        return redirect('home')
    error = None
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        remember_me = request.POST.get("remember_me")
        user = authenticate(request, username=email, password=password)
        if user is not None:
            auth_login(request, user)
            if remember_me:
                request.session.set_expiry(1209600)
            else:
                request.session.set_expiry(0)
            return redirect('home')
        else:
            error = "Invalid email or password."
    return render(request, 'base/auth.html', {'error': error})

def login(request):
    if request.user.is_authenticated:
        return redirect('home')
    error = None
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        remember_me = request.POST.get("remember_me")
        user = authenticate(request, username=email, password=password)
        if user is not None:
            auth_login(request, user)
            if remember_me:
                request.session.set_expiry(1209600)
            else:
                request.session.set_expiry(0)
            return redirect('home')
        else:
            error = "Invalid email or password."
    return render(request, 'leave_leisure/login.html', {'error': error})

def signup(request):
    departments = Department.objects.all()
    error = None
    if request.method == "POST":
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        email = request.POST.get("email")
        password = request.POST.get("password")
        department_id = request.POST.get("department")
        department = Department.objects.filter(pk=department_id).first()

        if not (first_name and last_name and email and password and department):
            error = "Please fill in all required fields."
        elif User.objects.filter(email=email).exists():
            error = "A user with this email already exists."
        else:
            try:
                user = User.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    department=department,
                )
                user.save()
                messages.success(request, "Account created! Please log in.")
                return redirect('login')
            except Exception as e:
                error = f"Signup failed: {e}"
    return render(request, 'leave_leisure/signup.html', {'departments': departments, 'error': error})

def forgot(request):
    return HttpResponse("not yet")

def contact(request):
    return HttpResponse("not yet")

@login_required
def home(request):
    user = request.user
    leave_balances = LeaveBalance.objects.filter(user=user)
    # Filter out female_only leave types for non-female users
    if user.gender != 'F':
        leave_balances = leave_balances.exclude(leave_type__female_only=True)
    leave_requests = LeaveRequest.objects.filter(user=user)
    absences = Absence.objects.filter(user=user)
    from datetime import date
    holidays = Holiday.objects.filter(start_date__gte=date.today()).order_by('start_date')
    next_holiday = holidays.first() if holidays.exists() else None

    
    # For upcoming leave: next leave request with start_date >= today
    upcoming_leave = leave_requests.filter(
        start_date__gte=date.today(),
        status__in=['approved', 'pending']
    ).order_by('start_date').first()

    context = {
        'user': user,
        'leave_balances': leave_balances,
        'absences': absences[:3],
        'recent_requests': leave_requests[:3],
        'next_holiday': next_holiday,
        'upcoming_leave': upcoming_leave,
    }
    return render(request, 'leave_leisure/dashboard/home.html', context)

@login_required
def leave_request_list(request):
    user = request.user
    all_requests = LeaveRequest.objects.filter(user=user).order_by('-start_date')
    all_absences = Absence.objects.filter(user=user).order_by('-date')
    leave_types = LeaveType.objects.all()
    statuses = [choice[0] for choice in LeaveRequest.STATUS_CHOICES]
    context = {
        'user': user,
        'all_requests': all_requests,
        'all_absences': all_absences,
        'leave_types': leave_types,
        'statuses': statuses,
    }
    return render(request, 'leave_leisure/dashboard/requests.html', context)

@login_required
def leave_request_create(request):
    user = request.user
    form = LeaveRequestForm(user=user)
    success = False

    if request.method == "POST":
        form = LeaveRequestForm(request.POST, user=user)
        if form.is_valid():
            leave_request = form.save(commit=False)
            leave_request.user = user
            leave_request.save()
            form = LeaveRequestForm(user=user)
            success = True

    context = get_leave_request_context(user, form=form, success=success)
    return render(request, 'leave_leisure/dashboard/request_leave.html', context)

@login_required
def edit_leave_request(request, pk):
    user = request.user
    leave_request = get_object_or_404(LeaveRequest, pk=pk, user=user, status='pending')
    if request.method == "POST":
        form = LeaveRequestForm(request.POST, instance=leave_request, user=user)
        if form.is_valid():
            form.save()
            return redirect('leave_request_create')
    else:
        form = LeaveRequestForm(instance=leave_request, user=user)
    context = get_leave_request_context(user, edit_form=form, edit_request=leave_request)
    return render(request, 'leave_leisure/dashboard/request_leave.html', context)

@login_required
def delete_leave_request(request, pk):
    user = request.user
    leave_request = get_object_or_404(LeaveRequest, pk=pk, user=user, status='pending')
    if request.method == "POST":
        leave_request.delete()
        return redirect('leave_request_create')
    leave_request.delete()
    return redirect('leave_request_create')

@login_required
def attendance_list(request):
    return HttpResponse("not yet")

@login_required
def notifications(request):
    return HttpResponse("not yet")

@login_required
def logout(request):
    auth_logout(request)
    return redirect('index')

def get_leave_request_context(user, form=None, edit_form=None, edit_request=None, success=False):
    context = {
        'form': form or LeaveRequestForm(user=user),
        'success': success,
    }
    if edit_form and edit_request:
        context['edit_form'] = edit_form
        context['edit_request'] = edit_request
    return context