from typing import Optional
import httpx
from config import settings
from schemas.auth import WeChatSession


async def get_wechat_session(code: str) -> Optional[WeChatSession]:
    url = "https://api.weixin.qq.com/sns/jscode2session"
    params = {
        "appid": settings.WECHAT_APP_ID,
        "secret": settings.WECHAT_APP_SECRET,
        "js_code": code,
        "grant_type": "authorization_code"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, params=params, timeout=10.0)
            data = response.json()
            
            if "errcode" in data:
                return None
            
            return WeChatSession(
                openid=data.get("openid"),
                session_key=data.get("session_key"),
                unionid=data.get("unionid")
            )
        except Exception:
            return None
