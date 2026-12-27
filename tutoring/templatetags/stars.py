from django import template

register = template.Library()


@register.filter
def rating_stars(value):
    if not value:
        return "No reviews yet"
    n = round(value)
    return "★" * n + "☆" * (5 - n) + f" {value:.1f}"
