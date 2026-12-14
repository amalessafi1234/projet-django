from django import template
from django.urls import reverse

register = template.Library()

@register.simple_tag(takes_context=True)
def menu_item(context, url_name, icon_class, label, template='partials/menu_item.html'):
    from django.template.loader import render_to_string
    request = context['request']
    is_active = request.resolver_match.url_name == url_name
    url = reverse(url_name)

    return render_to_string(template, {
        'url': url,
        'icon_class': icon_class,
        'label': label,
        'is_active': is_active,
    })