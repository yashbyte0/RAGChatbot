from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from ..models.user import User, OTP
from ..core.security import generate_otp, create_access_token
from .email_service import EmailService
from typing import Optional


class AuthService:
    @staticmethod
    async def request_otp(email: str, db: Session) -> dict:
        """Generate and send OTP for user verification"""
        print("Requesting OTP for email:", email)
        otp_code = generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=10)
        print("Generated OTP:", otp_code, "Expires at:", expires_at)
        # Save OTP to database
        otp = OTP(
            email=email,
            otp_code=otp_code,
            expires_at=expires_at
        )
        print("Saving OTP to database for email:", email)
        db.add(otp)
        db.commit()
        print("OTP saved to database for email:", email)
        # Send email
        await EmailService.send_otp_email(email, otp_code)

        return {"message": "OTP sent successfully", "email": email}

    @staticmethod
    def verify_otp(email: str, otp_code: str, db: Session) -> Optional[User]:
        """Verify OTP and create/activate user"""
        # Find valid OTP
        otp = db.query(OTP).filter(
            OTP.email == email,
            OTP.otp_code == otp_code,
            OTP.is_used == False,
            OTP.expires_at > datetime.utcnow()
        ).first()

        if not otp:
            return None

        # Mark OTP as used
        otp.is_used = True

        # Find or create user
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(email=email, is_verified=True)
            db.add(user)
        else:
            user.is_verified = True

        db.commit()
        db.refresh(user)

        return user

    @staticmethod
    def create_token(user: User) -> str:
        """Create JWT token for user"""
        access_token = create_access_token(
            data={"sub": user.email, "user_id": user.id}
        )
        return access_token

    @staticmethod
    def get_user_by_email(email: str, db: Session) -> Optional[User]:
        """Get user by email"""
        return db.query(User).filter(User.email == email).first()
