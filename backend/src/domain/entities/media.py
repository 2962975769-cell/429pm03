from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, TYPE_CHECKING

from ..value_objects import MediaType
from ..events import AggregateRoot, MediaAdded

if TYPE_CHECKING:
    from .capsule import Capsule


@dataclass
class Media(AggregateRoot):
    id: Optional[int] = None
    capsule_id: Optional[int] = None
    
    media_type: MediaType = MediaType.TEXT
    content: Optional[str] = None
    
    file_path: Optional[str] = None
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    
    duration: Optional[int] = None
    thumbnail_path: Optional[str] = None
    
    sort_order: int = 0
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    _capsule: Optional['Capsule'] = field(default=None, init=False, repr=False)
    
    def __post_init__(self):
        super().__post_init__()
    
    def set_capsule(self, capsule: 'Capsule') -> None:
        self._capsule = capsule
        if self.capsule_id is None:
            self.capsule_id = capsule.id
    
    def is_text(self) -> bool:
        return self.media_type == MediaType.TEXT
    
    def is_image(self) -> bool:
        return self.media_type == MediaType.IMAGE
    
    def is_audio(self) -> bool:
        return self.media_type == MediaType.AUDIO
    
    def is_video(self) -> bool:
        return self.media_type == MediaType.VIDEO
    
    def has_file(self) -> bool:
        return self.file_path is not None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "capsule_id": self.capsule_id,
            "media_type": self.media_type.value,
            "content": self.content,
            "file_path": self.file_path,
            "file_name": self.file_name,
            "file_size": self.file_size,
            "mime_type": self.mime_type,
            "duration": self.duration,
            "thumbnail_path": self.thumbnail_path,
            "sort_order": self.sort_order,
            "created_at": self.created_at.isoformat()
        }
    
    @classmethod
    def create_text(
        cls,
        content: str,
        capsule_id: int,
        sort_order: int = 0
    ) -> 'Media':
        if not content or not content.strip():
            raise ValueError("文字内容不能为空")
        
        media = cls(
            capsule_id=capsule_id,
            media_type=MediaType.TEXT,
            content=content.strip(),
            sort_order=sort_order
        )
        
        media.register_event(MediaAdded(
            media_id=0,
            capsule_id=capsule_id,
            media_type=MediaType.TEXT.value
        ))
        
        return media
    
    @classmethod
    def create_file(
        cls,
        media_type: MediaType,
        file_path: str,
        file_name: str,
        capsule_id: int,
        file_size: Optional[int] = None,
        mime_type: Optional[str] = None,
        duration: Optional[int] = None,
        thumbnail_path: Optional[str] = None,
        sort_order: int = 0
    ) -> 'Media':
        if not file_path:
            raise ValueError("文件路径不能为空")
        
        media = cls(
            capsule_id=capsule_id,
            media_type=media_type,
            file_path=file_path,
            file_name=file_name,
            file_size=file_size,
            mime_type=mime_type,
            duration=duration,
            thumbnail_path=thumbnail_path,
            sort_order=sort_order
        )
        
        media.register_event(MediaAdded(
            media_id=0,
            capsule_id=capsule_id,
            media_type=media_type.value
        ))
        
        return media
    
    @classmethod
    def from_orm_model(cls, orm_model: Any) -> 'Media':
        from models.models import Media as ORMMedia
        
        if not isinstance(orm_model, ORMMedia):
            raise TypeError(f"期望 ORMMedia，获得 {type(orm_model)}")
        
        return cls(
            id=orm_model.id,
            capsule_id=orm_model.capsule_id,
            media_type=orm_model.media_type,
            content=orm_model.content,
            file_path=orm_model.file_path,
            file_name=orm_model.file_name,
            file_size=orm_model.file_size,
            mime_type=orm_model.mime_type,
            duration=orm_model.duration,
            thumbnail_path=orm_model.thumbnail_path,
            sort_order=orm_model.sort_order,
            created_at=orm_model.created_at
        )
