from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.common import (
    AsyncCreateMethodBase,
    AsyncGetMethodBase,
    AsyncUpdateMethodBase,
    AsyncDeleteMethodBase,
)

from app.model.user import User
from app.schema import (
    RegisterRequest,
    ResetPasswordRequest,
    UserRole
)

from app.utils import hash_password
from app.validators import normalize_email

class UserCRUD(
    AsyncCreateMethodBase[User, RegisterRequest, RegisterRequest],
    AsyncGetMethodBase[User, RegisterRequest, RegisterRequest],
    AsyncUpdateMethodBase[User, RegisterRequest, RegisterRequest],
    AsyncDeleteMethodBase[User, RegisterRequest, RegisterRequest],
):
    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        return await self.get(db, email=normalize_email(email))
    
    async def get_by_email_or_404(self, db: AsyncSession, email: str) -> User:
        return await self.get_or_404(
            db,
            error_message="User not found",
            email=normalize_email(email),
        )
    async def get_by_id_or_404(self, db: AsyncSession, user_id: UUID) -> User:
        return await self.get_or_404(db, id=user_id, error_message="User not found")
    
    async def email_exists(self, db: AsyncSession, email: str) -> bool:
        return await self.exists(db, email=normalize_email(email))

    async def create_from_register(
            self,
            db: AsyncSession,
            request: RegisterRequest,
            *,
            commit: bool = True
    ) -> User:
        return await self.create(
            db,
            {
                "email": request.email,
                "name": request.default_name,
                "hashed_password": hash_password(request.password),
                "role": UserRole.CUSTOMER,
                "is_verified": False,
                "is_active": True
            },
            commit=commit
        )

    async def verify_email(
            self,
            db: AsyncSession, 
            user: User,
            *,
            commit: bool = True,
    ) -> User:
        return await self.update(
            db,
            user,
            {"is_verified": True},
            commit=commit
        )
    
    async def reset_password(
            self,
            db: AsyncSession,
            user: User,
            request: ResetPasswordRequest,
            *,
            commit: bool = True,
    ) -> User:
        return await self.update(
            db,
            user,
            {"hashed_password": hash_password(request.new_password)},
            commit=commit
        )
    
user_crud = UserCRUD(model=User)