from django import template
from django.utils.dateformat import format as date_format

register = template.Library()

@register.filter
def format_leave_dates(leave):
    if not leave:
        return ""
    start = date_format(leave.start_date, "j F Y")
    if leave.start_date == leave.end_date:
        return start
    end = date_format(leave.end_date, "j F Y")
    return f"{start} to {end}"