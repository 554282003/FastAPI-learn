from database import Base
from sqlalchemy.orm import Mapped , mapped_column , relationship
from sqlalchemy import ForeignKey

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] =mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True,nullable=False)
    email: Mapped[str]
    password: Mapped[str]

    tasks: Mapped[list["Task"]] = relationship(back_populates="task_user" ,cascade="all, delete-orphan")

