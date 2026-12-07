from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker , DeclarativeBase

Database_url = "sqlite:///./task.db"

engine = create_engine(Database_url , connect_args={"check_same_thread":False})

SessionLocal = sessionmaker(bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
