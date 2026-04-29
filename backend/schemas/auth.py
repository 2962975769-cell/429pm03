from typing import Optional
from pydantic import BaseModel, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    user_id: Optional[int] = None
    openid: Optional[str] = None


class WeChatLogin(BaseModel):
    code: str = Field(..., description="微信登录code")


class WeChatSession(BaseModel):
    openid: str
    session_key: str
    unionid: Optional[str] = None
