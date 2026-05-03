from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    bio: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class UserLoginResponse(BaseModel):
    userInfo: UserResponse
    token: str


class UpdateBioRequest(BaseModel):
    bio: str


class PasswordRequest(BaseModel):
    oldPassword: str
    newPassword: str
