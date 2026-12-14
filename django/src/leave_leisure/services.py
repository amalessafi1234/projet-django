from datetime import date, timedelta
from .models import LeaveRequest, LeaveSettings

# --------------------------
# User Services
# --------------------------
def calculate_attendance_rate(user, year=None):
    """
    Returns the user's attendance rate (%) for the given year.
    If no absences, returns 100.0.
    Otherwise: (workdays - absences) / workdays * 100, excluding holidays.
    """
    from leave_leisure.models import Absence, LeaveSettings
    from datetime import date, timedelta

    if year is None:
        year = date.today().year

    # Get absences for the user in the year
    absences = Absence.objects.filter(user=user, date__year=year)
    absences_count = absences.count()
    if absences_count == 0:
        return 100.0

    # Get workdays from settings
    settings = LeaveSettings.objects.first()
    workdays = settings.get_workdays() if settings else [0, 1, 2, 3, 4]

    # Get all holiday dates for the year
    holiday_dates = get_holiday_dates_for_year(year)

    # Count all workdays in the year, excluding holidays
    first_day = date(year, 1, 1)
    last_day = date(year, 12, 31)
    total_workdays = 0
    current = first_day
    while current <= last_day:
        if current.weekday() in workdays and current not in holiday_dates:
            total_workdays += 1
        current += timedelta(days=1)

    if total_workdays == 0:
        return 100.0  # Avoid division by zero

    attended_days = total_workdays - absences_count
    rate = (attended_days / total_workdays) * 100
    return round(rate, 2)


# --------------------------
# Holiday Services
# --------------------------
def get_holiday_dates_for_year(year):
    from leave_leisure.models import Holiday
    holidays = Holiday.objects.all()
    holiday_dates = set()

    for holiday in holidays:
        if holiday.is_recurring:
            # Adjust recurring holiday dates to the given year
            start_date = holiday.start_date.replace(year=year)
            end_date = holiday.end_date.replace(year=year)
        else:
            # Non-recurring holiday, only consider if it falls in the year
            if holiday.start_date.year != year and holiday.end_date.year != year:
                continue
            start_date = holiday.start_date
            end_date = holiday.end_date
        
        # Add all dates from start_date to end_date inclusive
        current = start_date
        while current <= end_date:
            holiday_dates.add(current)
            current += timedelta(days=1)

    return holiday_dates


# --------------------------
# LeaveRequest Services
# --------------------------

def get_leave_period(user, leave_type, start_date, end_date, holiday_dates):
    days = 0
    current = start_date
    settings = LeaveSettings.objects.first()
    workdays = settings.get_workdays() if settings else [0, 1, 2, 3, 4]

    while current <= end_date:
        if current.weekday() in workdays and current not in holiday_dates:
            days += 1
        current += timedelta(days=1)
    return days

def can_user_request_leave(user, leave_type, start_date, end_date, exclude_request_id=None):
    if start_date < date.today():
        return False, "You cannot request leave that starts in the past."
    
    from leave_leisure.services import get_leave_period, get_holiday_dates_for_year, calculate_leave_balance
    from leave_leisure.models import LeaveRequest

    year = start_date.year
    holiday_dates = get_holiday_dates_for_year(year)
    requested_days = get_leave_period(user, leave_type, start_date, end_date, holiday_dates)
    current_balance = calculate_leave_balance(user, leave_type, year)

    # If editing, add back the days from the existing request
    if exclude_request_id:
        try:
            old = LeaveRequest.objects.get(pk=exclude_request_id)
            old_days = get_leave_period(
                old.user, old.leave_type, old.start_date, old.end_date, holiday_dates
            )
            current_balance += old_days
        except LeaveRequest.DoesNotExist:
            pass

    if requested_days > current_balance:
        return False, f"Insufficient leave balance. You have {current_balance} days left, but requested {requested_days}."
    return True, None


# --------------------------
# LeaveBalance Services
# --------------------------
def ensure_all_leave_balances_for_user(user):
    from leave_leisure.models.leave import LeaveType, LeaveBalance
    for leave_type in LeaveType.objects.all():
        LeaveBalance.objects.get_or_create(user=user, leave_type=leave_type)

def ensure_leave_balance_for_all_users(leave_type):
    from leave_leisure.models.user import User
    from leave_leisure.models.leave import LeaveBalance
    for user in User.objects.all():
        LeaveBalance.objects.get_or_create(user=user, leave_type=leave_type)

def calculate_leave_balance(user, leave_type, year=None):
    if year is None:
        year = date.today().year
    
    max_days = leave_type.max_days

    # Get all holiday dates for the year
    holiday_dates = get_holiday_dates_for_year(year)
    
    # Sum of approved leave days taken in that year
    approved_leaves = LeaveRequest.objects.filter(
        user=user,
        leave_type=leave_type,
        status='approved',
        start_date__year=year
    )
    
    total_days_taken = sum(
        get_leave_period(
            leave.user, leave.leave_type, leave.start_date, leave.end_date, holiday_dates
        )
        for leave in approved_leaves
    )

    return max(max_days - total_days_taken, 0)  # no negative balances