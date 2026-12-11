"""Template access to the shared permission helpers, e.g. {% if user|can_change_tier:member %}."""

from django import template

from accounts import permissions

register = template.Library()


@register.filter
def can_change_tier(actor, target):
    return permissions.can_change_tier(actor, target)


@register.filter
def can_create_entry(user):
    return permissions.can_create_entry(user)
