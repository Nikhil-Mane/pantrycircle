"""Errors the account features can report."""

from app.core.errors import (
    BadRequestError,
    ForbiddenError,
    UnauthorizedError,
)


class InvalidCredentialsError(UnauthorizedError):
    code = "invalid_credentials"
    message = "The login details are not correct."


class EmailNotVerifiedError(ForbiddenError):
    code = "email_not_verified"
    message = "Confirm your email address before logging in."


class AccountSuspendedError(ForbiddenError):
    code = "account_suspended"
    message = "This account is suspended for a while because of repeated warnings."


class SignupNotAllowedError(ForbiddenError):
    code = "signup_not_allowed"
    message = "An account cannot be created with these details."


class AdminNeedsTwoFactorError(BadRequestError):
    code = "admin_needs_two_factor"
    message = "Administrators must keep two-factor login on."


class InvalidTokenError(BadRequestError):
    code = "invalid_token"
    message = "This link is not valid or has expired."


class InvalidCodeError(BadRequestError):
    code = "invalid_code"
    message = "The code is not correct or has expired."
