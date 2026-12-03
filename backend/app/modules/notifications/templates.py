"""Plain-text email templates. Translations are added in milestone 7."""

from enum import StrEnum


class Template(StrEnum):
    VERIFY_EMAIL = "verify_email"
    RESET_PASSWORD = "reset_password"  # noqa: S105 - template name, not a password
    LOGIN_CODE = "login_code"
    NEW_SUBSCRIBER = "new_subscriber"
    NEW_RECIPE = "new_recipe"
    NEW_COMMENT = "new_comment"
    NEW_RATING = "new_rating"
    WARNING = "warning"
    SUSPENDED = "suspended"
    # Not an email: the AI check of a delivered chat message.
    CHAT_CHECK = "chat_check"
    # Not an email: tells the worker to create the NEW_RECIPE emails in batches.
    NEW_RECIPE_FANOUT = "new_recipe_fanout"


# Free text typed by users (titles, comments, names) is left out, so these emails cannot be
# used to send spam. Usernames are allowed because their characters are restricted.
_TEMPLATES: dict[Template, tuple[str, str]] = {
    Template.VERIFY_EMAIL: (
        "Confirm your PantryCircle email",
        "Open this link to activate your account:\n\n{link}\n\n"
        "The link works once and expires in 24 hours. "
        "If you did not sign up, ignore this email.",
    ),
    Template.RESET_PASSWORD: (
        "Reset your PantryCircle password",
        "Open this link to choose a new password:\n\n{link}\n\n"
        "The link works once and expires in 30 minutes. "
        "If you did not ask for it, ignore this email.",
    ),
    Template.LOGIN_CODE: (
        "Your PantryCircle login code",
        "Your login code is {code}\n\nIt expires in 10 minutes. "
        "If you did not try to log in, change your password.",
    ),
    Template.NEW_SUBSCRIBER: (
        "You have a new subscriber",
        "{username} now subscribes to your recipes.\n\nSee their profile:\n{link}",
    ),
    Template.WARNING: (
        "Warning: your content was blocked",
        "Something you posted was blocked by the PantryCircle content rules.\n\n"
        "This is warning {count}. At {limit} warnings, an account is suspended.\n\n"
        "If you think this is a mistake, contact the PantryCircle team.",
    ),
    Template.SUSPENDED: (
        "Your PantryCircle account is suspended",
        "Your account has received too many warnings and is suspended until {until}.\n\n"
        "Your content is hidden during this time and has not been deleted.",
    ),
    Template.NEW_RECIPE: (
        "{username} shared a new recipe",
        "{username} posted a new recipe:\n\n{link}\n\n"
        "You receive this because you subscribe to {username}. "
        "To stop these emails, unsubscribe on their profile.",
    ),
    Template.NEW_COMMENT: (
        "New comment on your recipe",
        "{username} commented on your recipe:\n\n{link}\n\n"
        "More comments in the same hour will not send another email.",
    ),
    Template.NEW_RATING: (
        "New rating on your recipe",
        "{username} rated your recipe:\n\n{link}\n\n"
        "More ratings in the same hour will not send another email.",
    ),
}


def render(template: Template, context: dict[str, str]) -> tuple[str, str]:
    subject, body = _TEMPLATES[template]
    return subject.format(**context), body.format(**context)
