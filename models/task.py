from database import Base
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped , mapped_column , relationship

class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] =mapped_column(primary_key=True)
    title: Mapped[str]
    description: Mapped[str]
    completed: Mapped[bool] = mapped_column(default=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id") , nullable=False , index=True)

    task_user: Mapped["User"] = relationship(back_populates="tasks")
