from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
import sys
import asyncio
from pathlib import Path
import os

# Add parent directories to path for imports
current_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(current_dir))

from database.db import get_db
from database.models import Book, Chapter
from app.core.scraper import scraper
import uuid

# This will be set by main.py
bg_tasks = None
DOWNLOAD_DIR = Path("./downloads")


class BookRequest(BaseModel):
    """Request body for requesting a book"""
    book_url: str


router = APIRouter(prefix="/api/books", tags=["books"])


@router.get("/search")
async def search_books(q: str, db: AsyncSession = Depends(get_db)):
    """Search for books on novelbin"""
    if not q or len(q) < 2:
        raise HTTPException(status_code=400, detail="Query too short")

    results = await scraper.search(q)
    return {"results": results, "count": len(results)}


@router.get("/popular")
async def get_popular_books(page: int = 1, db: AsyncSession = Depends(get_db)):
    """Get popular/trending books"""
    results = await scraper.get_popular_books(page)
    return {"results": results, "count": len(results), "page": page}


@router.post("/request/{book_id}")
async def request_book(
    book_id: str, 
    request: BookRequest,
    db: AsyncSession = Depends(get_db)
):
    """Request a book for download"""
    try:
        book_url = request.book_url
        print(f"\n{'='*70}")
        print(f"[1] ENDPOINT: Requesting book with ID: {book_id}")
        print(f"[1] ENDPOINT: URL: {book_url}")
        
        # Get book details from novelbin
        print(f"[2] ENDPOINT: Calling scraper.get_book_details()...")
        details = await scraper.get_book_details(book_url)
        print(f"[2] ENDPOINT: Got book details. Title: {details['title'] if details else 'NONE'}")
        if not details:
            raise HTTPException(status_code=400, detail="Could not fetch book details")

        # Check if already exists
        result = await db.execute(select(Book).where(Book.novelbin_url == book_url))
        existing = result.scalar_one_or_none()

        if existing:
            print(f"[3] ENDPOINT: Book already exists with ID: {existing.id}")
            print(f"[3] ENDPOINT: Current status: {existing.status}")
            
            # If book exists but hasn't been downloaded, trigger download
            if existing.status in ["pending", "downloading", "error"]:
                print(f"[3] ENDPOINT: Book exists but needs download. Triggering download...")
                if bg_tasks:
                    print(f"[4] ENDPOINT: Creating async task for download_new_book...")
                    task = asyncio.create_task(bg_tasks.download_new_book(existing))
                    print(f"[4] ENDPOINT: Task created: {task}")
                return {
                    "message": "Book download triggered",
                    "book_id": existing.id,
                    "status": "downloading",
                }
            else:
                return {
                    "message": "Book already exists",
                    "book_id": existing.id,
                    "status": existing.status,
                }

        # Create new book entry
        print(f"[3] ENDPOINT: Creating new book entry...")
        new_book = Book(
            id=str(uuid.uuid4()),
            title=details["title"],
            author=details["author"],
            description=details["description"],
            cover_url=details["cover_url"],
            novelbin_url=book_url,
            total_chapters=details["total_chapters"],
            genre=details.get("genres", ""),
            status="downloading",
        )

        db.add(new_book)
        await db.commit()
        await db.refresh(new_book)
        print(f"[3] ENDPOINT: Book saved to database with ID: {new_book.id}")

        # Trigger download in background if bg_tasks is available
        print(f"[4] ENDPOINT: bg_tasks available: {bg_tasks is not None}")
        if bg_tasks:
            print(f"[4] ENDPOINT: Creating async task for download_new_book...")
            task = asyncio.create_task(bg_tasks.download_new_book(new_book))
            print(f"[4] ENDPOINT: Task created: {task}")
        else:
            print(f"[4] ENDPOINT: ERROR - bg_tasks is None!")

        print(f"{'='*70}\n")
        
        return {
            "message": "Book added to queue",
            "book_id": new_book.id,
            "status": new_book.status,
        }

    except HTTPException:
        await db.rollback()
        raise
    except Exception as e:
        await db.rollback()
        print(f"[ERROR] Exception in request_book: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.get("/")
async def get_all_books(
    sort_by: str = "updated",
    filter_status: str = None,
    db: AsyncSession = Depends(get_db),
):
    """Get all books with optional sorting and filtering"""
    try:
        query = select(Book)

        if filter_status:
            query = query.where(Book.status == filter_status)

        # Apply sorting
        if sort_by == "newest":
            query = query.order_by(desc(Book.created_at))
        elif sort_by == "chapters":
            query = query.order_by(desc(Book.total_chapters))
        elif sort_by == "popular":
            query = query.order_by(desc(Book.views))
        else:  # updated (default)
            query = query.order_by(desc(Book.updated_at))

        result = await db.execute(query)
        books = result.scalars().all()

        return {
            "books": [
                {
                    "id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "cover_url": book.cover_url,
                    "status": book.status,
                    "downloaded_chapters": book.downloaded_chapters,
                    "total_chapters": book.total_chapters,
                    "genre": book.genre,
                    "rating": book.rating,
                    "updated_at": book.updated_at.isoformat(),
                }
                for book in books
            ],
            "count": len(books),
        }
    except Exception as e:
        print(f"ERROR in get_all_books: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/library/existing")
async def get_existing_books(db: AsyncSession = Depends(get_db)):
    """Get all books already in the library (scans downloads folder)"""
    try:
        books = []
        
        # Scan the downloads directory for books
        if DOWNLOAD_DIR.exists():
            for item_path in DOWNLOAD_DIR.iterdir():
                if item_path.is_dir():
                    # Check if this is a book folder (contains ch_*.txt files)
                    chapter_files = list(item_path.glob("ch_*.txt"))
                    
                    if chapter_files:  # This is a book folder
                        book_name = item_path.name
                        chapter_count = len(chapter_files)
                        
                        # Check for EPUB file
                        epub_files = list(item_path.glob("*.epub"))
                        epub_exists = len(epub_files) > 0
                        epub_path = str(epub_files[0]) if epub_files else None
                        
                        # Try to get cover from database if book was added
                        cover_url = None
                        try:
                            result = await db.execute(select(Book).where(Book.title == book_name))
                            book_db = result.scalar_one_or_none()
                            if book_db:
                                cover_url = book_db.cover_url
                        except:
                            pass
                        
                        books.append({
                            "id": book_name,
                            "title": book_name,
                            "downloaded_chapters": chapter_count,
                            "has_epub": epub_exists,
                            "epub_path": epub_path,
                            "path": str(item_path),
                            "cover_url": cover_url,
                        })
                    else:
                        # This is a series folder, look for books inside
                        for book_path in item_path.iterdir():
                            if book_path.is_dir():
                                chapter_files = list(book_path.glob("ch_*.txt"))
                                
                                if chapter_files:
                                    book_name = book_path.name
                                    chapter_count = len(chapter_files)
                                    
                                    # Check for EPUB file
                                    epub_files = list(book_path.glob("*.epub"))
                                    epub_exists = len(epub_files) > 0
                                    epub_path = str(epub_files[0]) if epub_files else None
                                    
                                    # Try to get cover from database if book was added
                                    cover_url = None
                                    try:
                                        result = await db.execute(select(Book).where(Book.title == book_name))
                                        book_db = result.scalar_one_or_none()
                                        if book_db:
                                            cover_url = book_db.cover_url
                                    except:
                                        pass
                                    
                                    books.append({
                                        "id": book_name,
                                        "title": book_name,
                                        "downloaded_chapters": chapter_count,
                                        "has_epub": epub_exists,
                                        "epub_path": epub_path,
                                        "path": str(book_path),
                                        "cover_url": cover_url,
                                    })
        
        # Sort books alphabetically
        books.sort(key=lambda x: x["title"])
        
        return {
            "library": books,
            "total_books": len(books),
        }
    except Exception as e:
        print(f"ERROR in get_existing_books: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/library/db")


@router.get("/{book_id}")
async def get_book_details(book_id: str, db: AsyncSession = Depends(get_db)):
    """Get detailed info about a book"""
    result = await db.execute(select(Book).where(Book.id == book_id))
    book = result.scalar_one_or_none()

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # Get chapters
    chapters_result = await db.execute(
        select(Chapter)
        .where(Chapter.book_id == book_id)
        .order_by(Chapter.chapter_number)
    )
    chapters = chapters_result.scalars().all()

    return {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "description": book.description,
        "cover_url": book.cover_url,
        "status": book.status,
        "downloaded_chapters": book.downloaded_chapters,
        "total_chapters": book.total_chapters,
        "genre": book.genre,
        "rating": book.rating,
        "chapters": [
            {
                "number": ch.chapter_number,
                "title": ch.title,
                "downloaded": ch.downloaded,
            }
            for ch in chapters
        ],
    }


@router.delete("/{book_id}")
async def delete_book(book_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a book and its chapters"""
    result = await db.execute(select(Book).where(Book.id == book_id))
    book = result.scalar_one_or_none()

    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # Delete chapters and files
    chapters_result = await db.execute(
        select(Chapter).where(Chapter.book_id == book_id)
    )
    chapters = chapters_result.scalars().all()

    for chapter in chapters:
        if chapter.content_file and Path(chapter.content_file).exists():
            Path(chapter.content_file).unlink()
        await db.delete(chapter)

    await db.delete(book)
    await db.commit()

    return {"message": "Book deleted"}
