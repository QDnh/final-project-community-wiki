"""Uploaded images: only real JPG, PNG, WebP and GIF files."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.template.defaultfilters import filesizeformat
from PIL import Image

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}  # As Pillow names them.
ALLOWED_EXTENSIONS = ["jpg", "jpeg", "png", "webp", "gif"]
NOT_ALLOWED = "Upload a real image file: JPG, PNG, WebP or GIF."


def size_limit_text():
    """The upload limit in readable form, such as "2.0 MB"."""
    return filesizeformat(settings.MAX_IMAGE_SIZE)


def validate_image_size(file):
    """Refuse new uploads over the MAX_IMAGE_SIZE setting."""
    if getattr(file, "_committed", True):
        return  # Already stored, so it was checked when uploaded.
    if file.size > settings.MAX_IMAGE_SIZE:
        raise ValidationError(
            f"This image is too large ({filesizeformat(file.size)}). "
            f"The limit is {size_limit_text()}.",
            code="image_too_large",
        )


def validate_image_format(file):
    """Check what the file really contains, not just its name."""
    if getattr(file, "_committed", True):
        return  # Already stored, so it was checked when uploaded.
    try:
        with Image.open(file) as image:
            image_format = image.format
    except Exception as error:
        raise ValidationError(NOT_ALLOWED, code="invalid_image") from error
    finally:
        file.seek(0)
    if image_format not in ALLOWED_FORMATS:
        raise ValidationError(NOT_ALLOWED, code="invalid_image")


class UploadedImageField(models.ImageField):
    """An image field that accepts only real JPG, PNG, WebP and GIF files."""

    default_validators = [
        FileExtensionValidator(ALLOWED_EXTENSIONS, message=NOT_ALLOWED),
        validate_image_size,
        validate_image_format,
    ]

    def formfield(self, **kwargs):
        # The form's own "not an image" check uses the same message.
        field = super().formfield(**kwargs)
        field.error_messages["invalid_image"] = NOT_ALLOWED
        return field
