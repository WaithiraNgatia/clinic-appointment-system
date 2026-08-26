from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.patient import Patient
from app.schemas.auth import OtpRequest, OtpVerify, SessionOut
from app.services.otp import get_patient_from_token, request_otp, verify_otp

router = APIRouter(prefix="/auth", tags=["auth"])
bearer_scheme = HTTPBearer(auto_error=False)



@router.post("/otp/request", status_code=status.HTTP_202_ACCEPTED)
def request_otp_endpoint(payload: OtpRequest, db: Session = Depends(get_db)) -> dict:
    request_otp(db, payload.email)
    return {
        "detail": "If an account exists for this email, a verification code has been sent."
    }


@router.post("/otp/verify", response_model=SessionOut)
def verify_otp_endpoint(payload: OtpVerify, db: Session = Depends(get_db)) -> SessionOut:
    session = verify_otp(db, payload.email, payload.code)
    return SessionOut(token=session.token, expires_at=session.expires_at)


# def get_current_patient(
#     authorization: str | None = Header(default=None),
#     db: Session = Depends(get_db),
# ) -> Patient:
#     """
#     Dependency for any endpoint that requires a verified patient session
#     (e.g. GET /appointments/mine). Expects `Authorization: Bearer <token>`.
#     """
#     if authorization is None or not authorization.startswith("Bearer "):
#         raise HTTPException(
#             status.HTTP_401_UNAUTHORIZED, "Missing or invalid Authorization header."
#         )
#     token = authorization.removeprefix("Bearer ")
#     return get_patient_from_token(db, token)
def get_current_patient(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Patient:
    """
    Dependency for any endpoint that requires a verified patient session
    (e.g. GET /appointments/mine). Using FastAPI's HTTPBearer (rather than
    a plain Header string) means Swagger renders a proper "Authorize"
    padlock button — fill in the token once, it's attached to every
    protected request automatically, no re-pasting per endpoint.
    """
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Missing or invalid Authorization header."
        )
    return get_patient_from_token(db, credentials.credentials)