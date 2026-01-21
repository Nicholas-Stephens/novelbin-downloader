from sqlalchemy import Column, String, Integer, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class Book(Base):
    __tablename__ = "books"

    id = Column(String, primary_key=True)  # novelbin book ID
    title = Column(String, nullable=False, unique=True)
    author = Column(String)
    description = Column(Text)
    cover_url = Column(String)
    novelbin_url = Column(String, unique=True)
    total_chapters = Column(Integer, default=0)
    downloaded_chapters = Column(Integer, default=0)
    status = Column(String, default="pending")  # pending, downloading, completed
    genre = Column(String)
    rating = Column(String)
    views = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_chapter_check = Column(DateTime)
    epub_created_at = Column(DateTime)


class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(String, primary_key=True)  # book_id_chapter_num
    book_id = Column(String, nullable=False)
    chapter_number = Column(Integer, nullable=False)
    title = Column(String)
    content_file = Column(String)  # path to txt file
    downloaded = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
