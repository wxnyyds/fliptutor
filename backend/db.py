
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime

DATABASE_URL = "sqlite:///./fliptutor.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class LectureRecord(Base):
    __tablename__ = "lecture_records"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    topic = Column(String(256), index=True)
    lecture_text = Column(Text)
    ai_questions_json = Column(Text)  # JSON
    ai_feedback_json = Column(Text)   # JSON
    score = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User")

class EmbeddingRecord(Base):
    __tablename__ = "embeddings"
    id = Column(Integer, primary_key=True, index=True)
    lecture_id = Column(Integer, ForeignKey("lecture_records.id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    topic = Column(String(256), index=True)
    vector_json = Column(Text)  # 存储 float 列表的 JSON
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)
