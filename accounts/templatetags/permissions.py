"""Template access to the shared permission helpers, e.g. {% if user|can_change_tier:member %}."""

from django import template

from accounts import permissions

register = template.Library()


@register.filter
def can_change_tier(actor, target):
    return permissions.can_change_tier(actor, target)


@register.filter
def can_delete_user(actor, target):
    return permissions.can_delete_user(actor, target)


@register.filter
def can_create_entry(user):
    return permissions.can_create_entry(user)


@register.filter
def can_edit_entry(user, entry):
    return permissions.can_edit_entry(user, entry)


@register.filter
def can_delete_entry(user, entry):
    return permissions.can_delete_entry(user, entry)


@register.filter
def can_manage_authors(user, entry):
    return permissions.can_manage_authors(user, entry)
