import httpx
from fastapi import status

from app.core.config import settings
from app.core.exceptions import AppError


class BusinessCentralAuthClient:
    """
    Validates credentials against BC240 On-Prem via OData/API only.
    This client never stores or returns the supplied password.
    """

    async def validate_credentials(self, username: str, password: str) -> None:
        auth = httpx.BasicAuth(username=username, password=password)
        try:
            async with httpx.AsyncClient(timeout=settings.BC_TIMEOUT_SECONDS, verify=True) as client:
                response = await client.get(str(settings.BC_AUTH_URL), auth=auth)
        except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError) as exc:
            raise AppError("Authentication service unavailable", 503, "auth_service_unavailable") from exc
        except httpx.HTTPError as exc:
            raise AppError("Authentication service unavailable", 503, "auth_service_unavailable") from exc

        if response.status_code == status.HTTP_200_OK:
            return
        if response.status_code == status.HTTP_401_UNAUTHORIZED:
            raise AppError("Invalid username or password", 401, "invalid_credentials")
        if response.status_code == status.HTTP_403_FORBIDDEN:
            raise AppError("Invalid username or password", 401, "invalid_credentials")
        if response.status_code >= 400:
            raise AppError("Authentication service unavailable", 503, "auth_service_unavailable")
