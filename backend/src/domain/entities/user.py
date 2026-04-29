from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any

from ..value_objects import UserRole
from ..events import AggregateRoot, UserLoggedIn, UserProfileUpdated


@dataclass
class User(AggregateRoot):
    id: Optional[int] = None
    
    openid: str = ""
    session_key: Optional[str] = None
    unionid: Optional[str] = None
    
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None
    
    role: UserRole = UserRole.USER
    is_active: bool = True
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    _capsules: List = field(default_factory=list, init=False, repr=False)
    _received_capsules: List = field(default_factory=list, init=False, repr=False)
    
    def __post_init__(self):
        super().__post_init__()
        if not self.openid:
            raise ValueError("用户openid不能为空")
    
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN
    
    def update_profile(
        self,
        nickname: Optional[str] = None,
        avatar_url: Optional[str] = None
    ) -> None:
        updated_fields = []
        
        if nickname is not None:
            self.nickname = nickname.strip() if nickname else None
            updated_fields.append("nickname")
        
        if avatar_url is not None:
            self.avatar_url = avatar_url
            updated_fields.append("avatar_url")
        
        if updated_fields:
            self.updated_at = datetime.utcnow()
            
            self.register_event(UserProfileUpdated(
                user_id=self.id or 0,
                updated_fields=updated_fields
            ))
    
    def mark_logged_in(self) -> None:
        self.updated_at = datetime.utcnow()
        
        self.register_event(UserLoggedIn(
            user_id=self.id or 0,
            openid=self.openid
        ))
    
    def get_display_name(self) -> str:
        if self.nickname:
            return self.nickname
        return f"用户_{self.openid[-8:]}" if self.openid else "未知用户"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "openid": self.openid,
            "unionid": self.unionid,
            "nickname": self.nickname,
            "avatar_url": self.avatar_url,
            "role": self.role.value,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
    
    @classmethod
    def create(
        cls,
        openid: str,
        session_key: Optional[str] = None,
        unionid: Optional[str] = None,
        nickname: Optional[str] = None,
        avatar_url: Optional[str] = None
    ) -> 'User':
        if not openid or not openid.strip():
            raise ValueError("用户openid不能为空")
        
        user = cls(
            openid=openid.strip(),
            session_key=session_key,
            unionid=unionid,
            nickname=nickname.strip() if nickname else None,
            avatar_url=avatar_url
        )
        
        return user
    
    @classmethod
    def from_orm_model(cls, orm_model: Any) -> 'User':
        from models.models import User as ORMUser
        
        if not isinstance(orm_model, ORMUser):
            raise TypeError(f"期望 ORMUser，获得 {type(orm_model)}")
        
        return cls(
            id=orm_model.id,
            openid=orm_model.openid,
            session_key=orm_model.session_key,
            unionid=orm_model.unionid,
            nickname=orm_model.nickname,
            avatar_url=orm_model.avatar_url,
            role=orm_model.role,
            is_active=orm_model.is_active,
            created_at=orm_model.created_at,
            updated_at=orm_model.updated_at
        )
