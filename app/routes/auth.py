from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..core.database import get_db
from ..schemas.user import OTPRequest, OTPVerify, Token, UserResponse
from ..services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/request-otp")
async def request_otp(request: OTPRequest, db: Session = Depends(get_db)):
    """Request OTP for email verification"""
    result = await AuthService.request_otp(request.email, db)
    return result


@router.post("/verify-otp", response_model=Token)
async def verify_otp(request: OTPVerify, db: Session = Depends(get_db)):
    """Verify OTP and get access token"""
    user = AuthService.verify_otp(request.email, request.otp_code, db)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP"
        )

    access_token = AuthService.create_token(user)

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user = Depends(get_db)):
    """Get current user information"""
    from ..utils.dependencies import get_current_user
    user = await get_current_user(current_user)
    return user
