from django import template

register = template.Library()

@register.filter
def status_to_button(status):
    return {
        "approved": "is-success",
        "pending": "is-warning",
        "rejected": "is-danger",
        "cancelled": "is-dark",
    }.get(status, "is-light")

@register.filter
def status_to_text(status):
    return {
        "approved": "has-text-success",
        "pending": "has-text-warning",
        "rejected": "has-text-danger",
        "cancelled": "has-text-dark",
    }.get(status, "has-text-grey")

@register.filter
def status_to_tag(status):
    return {
        "approved": "is-success",
        "pending": "is-warning",
        "rejected": "is-danger",
        "cancelled": "is-dark",
    }.get(status, "is-light")