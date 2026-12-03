from typing import Annotated

from fastapi import APIRouter, Cookie, Form, Response, UploadFile, status

from app.core.database import SessionDep
from app.core.dependencies import (
    ClientIpDep,
    ModeratorDep,
    RateLimiterDep,
    SettingsDep,
    StorageDep,
)
from app.core.errors import UnauthorizedError
from app.modules.auth import login as login_service
from app.modules.auth import password_reset, registration, sessions
from app.modules.auth.cookies import (
    DEVICE_COOKIE,
    SESSION_COOKIE,
    clear_login_cookies,
    set_login_cookies,
)
from app.modules.auth.dependencies import CurrentUser
from app.modules.auth.schemas import (
    MAX_PASSWORD_LENGTH,
    EmailRequest,
    LoginCodeRequest,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TwoFactorRequest,
    VerifyEmailRequest,
)
from app.modules.users.schemas import OwnProfile

router = APIRouter(prefix="/auth", tags=["auth"])

DeviceCookie = Annotated[str | None, Cookie(alias=DEVICE_COOKIE)]
SessionCookie = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    session: SessionDep,
    settings: SettingsDep,
    limiter: RateLimiterDep,
    moderator: ModeratorDep,
    client_ip: ClientIpDep,
) -> MessageResponse:
    await registration.register(session, settings, limiter, moderator, data, client_ip)
    return MessageResponse()


@router.post("/register/picture")
async def register_picture(
    username: Annotated[str, Form(max_length=30)],
    password: Annotated[str, Form(max_length=MAX_PASSWORD_LENGTH)],
    file: UploadFile,
    session: SessionDep,
    settings: SettingsDep,
    limiter: RateLimiterDep,
    moderator: ModeratorDep,
    storage: StorageDep,
    client_ip: ClientIpDep,
) -> MessageResponse:
    await registration.add_signup_picture(
        session,
        settings,
        limiter,
        moderator,
        storage,
        username=username,
        password=password,
        data=await file.read(),
        client_ip=client_ip,
    )
    return MessageResponse()


@router.post("/verify-email")
async def verify_email(data: VerifyEmailRequest, session: SessionDep) -> MessageResponse:
    await registration.verify_email(session, data.token)
    return MessageResponse()


@router.post("/resend-verification")
async def resend_verification(
    data: EmailRequest,
    session: SessionDep,
    settings: SettingsDep,
    limiter: RateLimiterDep,
    client_ip: ClientIpDep,
) -> MessageResponse:
    await registration.resend_verification(session, settings, limiter, data.email, client_ip)
    return MessageResponse()


@router.post("/login")
async def login(
    data: LoginRequest,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
    limiter: RateLimiterDep,
    client_ip: ClientIpDep,
) -> LoginResponse:
    result = await login_service.login(session, settings, limiter, data, client_ip)
    if isinstance(result, login_service.CodeChallenge):
        return LoginResponse(two_factor_challenge_id=result.challenge_id)
    set_login_cookies(response, settings, result)
    return LoginResponse(user=OwnProfile.from_user(result.user))


@router.post("/login/code")
async def login_with_code(
    data: LoginCodeRequest,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
    limiter: RateLimiterDep,
    client_ip: ClientIpDep,
) -> LoginResponse:
    credentials = await login_service.verify_login_code(
        session, settings, limiter, data.challenge_id, data.code, client_ip
    )
    set_login_cookies(response, settings, credentials)
    return LoginResponse(user=OwnProfile.from_user(credentials.user))


@router.post("/restore")
async def restore(
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
    device_token: DeviceCookie = None,
) -> OwnProfile:
    if not device_token:
        raise UnauthorizedError()
    # Cookies are not cleared on failure: another tab may have just stored a newer token.
    credentials = await sessions.restore_session(session, settings, device_token)
    set_login_cookies(response, settings, credentials)
    return OwnProfile.from_user(credentials.user)


@router.get("/me")
async def me(user: CurrentUser) -> OwnProfile:
    return OwnProfile.from_user(user)


@router.post("/logout")
async def logout(
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
    session_token: SessionCookie = None,
    device_token: DeviceCookie = None,
) -> MessageResponse:
    await sessions.logout(session, session_token=session_token, device_token=device_token)
    clear_login_cookies(response, settings)
    return MessageResponse()


@router.post("/forgot-password")
async def forgot_password(
    data: EmailRequest,
    session: SessionDep,
    settings: SettingsDep,
    limiter: RateLimiterDep,
    client_ip: ClientIpDep,
) -> MessageResponse:
    await password_reset.request_password_reset(session, settings, limiter, data.email, client_ip)
    return MessageResponse()


@router.post("/reset-password")
async def reset_password(
    data: ResetPasswordRequest,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> MessageResponse:
    await password_reset.reset_password(session, data.token, data.password)
    clear_login_cookies(response, settings)
    return MessageResponse()


@router.put("/two-factor")
async def two_factor(
    data: TwoFactorRequest,
    user: CurrentUser,
    session: SessionDep,
    limiter: RateLimiterDep,
) -> OwnProfile:
    updated = await login_service.set_two_factor(
        session, limiter, user, enabled=data.enabled, password=data.password
    )
    return OwnProfile.from_user(updated)
