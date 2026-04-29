from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import get_db, User
from schemas.auth import Token, WeChatLogin
from services.auth import create_access_token
from services.wechat import get_wechat_session
from config import settings

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=Token)
async def wechat_login(
    login_data: WeChatLogin,
    db: AsyncSession = Depends(get_db)
):
    session = await get_wechat_session(login_data.code)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="微信登录失败，请稍后重试"
        )
    
    result = await db.execute(select(User).where(User.openid == session.openid))
    user = result.scalar_one_or_none()
    
    if user:
        user.session_key = session.session_key
        if session.unionid:
            user.unionid = session.unionid
        await db.commit()
    else:
        user = User(
            openid=session.openid,
            session_key=session.session_key,
            unionid=session.unionid
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    
    access_token = create_access_token(
        user_id=user.id,
        openid=user.openid,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return Token(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
