import secrets
import string

from .models import User
from PIL import Image, UnidentifiedImageError


def generate_username(first_name, last_name):

    first_name = first_name.lower().strip()
    last_name = last_name.lower().strip()

    base_username = f'{first_name}{last_name}'

    username = base_username

    counter = 1

    while User.objects.filter(
        username=username
    ).exists():

        username = f'{base_username}{counter}'

        counter += 1

    return username

def generate_temporary_password(length=12):

    characters = (
        string.ascii_letters
        + string.digits
        + '!@#$%^&*'
    )

    return ''.join(
        secrets.choice(characters)
        for _ in range(length)
    )

def delete_profile_photo(staff_profile):
    """
    Safely delete a staff profile photo from storage.
    """
    if not staff_profile.profile_photo:
        return

    photo = staff_profile.profile_photo

    try:
        if photo.storage.exists(photo.name):
            photo.storage.delete(photo.name)
    except Exception:
        # Never allow a file deletion problem to break
        # the profile update process.
        pass



ALLOWED_PROFILE_IMAGE_TYPES = {
    'image/jpeg',
    'image/png',
    'image/webp',
}

MAX_PROFILE_PHOTO_SIZE = 5 * 1024 * 1024  # 5 MB
MAX_PROFILE_PHOTO_DIMENSION = 5000


def validate_profile_photo(photo):
    """
    Validate that an uploaded profile photo is:
    - within the allowed file size
    - an allowed image MIME type
    - a genuine readable image
    - within safe dimensions
    """

    if not photo:
        return False, 'Please select a profile photo.'

    if photo.size > MAX_PROFILE_PHOTO_SIZE:
        return False, 'Profile photo must be 5 MB or smaller.'

    if photo.content_type not in ALLOWED_PROFILE_IMAGE_TYPES:
        return False, 'Please upload a JPG, PNG, or WebP image.'

    try:
        photo.seek(0)

        image = Image.open(photo)

        # Verify the actual image contents.
        image.verify()

        # Rewind because verify() consumes the file.
        photo.seek(0)

        # Re-open the image so we can safely inspect dimensions.
        image = Image.open(photo)

        width, height = image.size

        if (
            width > MAX_PROFILE_PHOTO_DIMENSION
            or height > MAX_PROFILE_PHOTO_DIMENSION
        ):
            return False, (
                'Profile photo dimensions must not exceed '
                '5000 × 5000 pixels.'
            )

        # Force Pillow to load the image.
        image.load()

        photo.seek(0)

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
    ):
        return False, (
            'The uploaded file is not a valid image.'
        )

    return True, None










