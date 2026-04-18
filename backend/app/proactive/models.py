from dataclasses import dataclass, field
from datetime import datetime
import uuid


@dataclass
class ProactiveMessage:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = ""
    user_id: str = ""
    content: str = ""
    seen: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)
