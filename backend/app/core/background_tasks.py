import asyncio
import schedule
from datetime import datetime
from sqlalchemy import select
from database.db import AsyncSessionLocal
from database.models import Book
from app.core.scraper import scraper
from app.core.epub_generator import EPUBGenerator
import aiofiles
from pathlib import Path


class BackgroundTasks:
    def __init__(self, download_dir: str = "./downloads", epub_dir: str = "./epubs"):
        self.download_dir = Path(download_dir)
        self.epub_dir = Path(epub_dir)
        self.epub_gen = EPUBGenerator(epub_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)

    async def scan_for_new_chapters(self):
        """Scan all downloaded books for new chapters every 24 hours"""
        print("Starting chapter scan...")
        async with AsyncSessionLocal() as session:
            # Get all downloaded books
            result = await session.execute(
                select(Book).where(Book.status == "completed")
            )
            books = result.scalars().all()

            for book in books:
                try:
                    # Get latest chapters from novelbin
                    latest_chapters = await scraper.get_chapters(book.novelbin_url)

                    if latest_chapters:
                        latest_count = len(latest_chapters)
                        if latest_count > book.total_chapters:
                            print(
                                f"Found {latest_count - book.total_chapters} new chapters for {book.title}"
                            )

                            # Download new chapters
                            new_chapters = latest_chapters[book.total_chapters :]
                            await self.download_chapters(book, new_chapters, session)

                            # Regenerate EPUB
                            await self.regenerate_epub(book, session)

                            book.last_chapter_check = datetime.utcnow()
                            await session.commit()
                except Exception as e:
                    print(f"Error scanning {book.title}: {e}")

    async def download_chapters(self, book, chapters, session):
        """Download chapters and save as txt files"""
        book_dir = self.download_dir / book.title
        book_dir.mkdir(parents=True, exist_ok=True)

        downloaded_count = 0
        for chapter in chapters:
            try:
                content = await scraper.get_chapter_content(chapter["url"])
                if content:
                    # Save as txt file
                    chapter_file = book_dir / f"ch_{chapter['number']:03d}.txt"
                    # Write with standardized format: "Chapter X" (no title, no date)
                    chapter_title = f"Chapter {chapter['number']}"
                    async with aiofiles.open(chapter_file, "w", encoding="utf-8") as f:
                        await f.write(f"{chapter_title}\n\n{content}")

                    downloaded_count += 1
                    await asyncio.sleep(1)  # Rate limiting
            except Exception as e:
                print(f"Error downloading chapter {chapter['number']}: {e}")

        book.downloaded_chapters = (
            book.total_chapters + downloaded_count
            if book.status == "completed"
            else downloaded_count
        )
        book.total_chapters = max(
            book.total_chapters, book.downloaded_chapters + len(chapters)
        )

    async def regenerate_epub(self, book, session):
        """Regenerate EPUB with all chapters"""
        try:
            book_dir = self.download_dir / book.title
            chapters_data = []

            # Read all chapter files
            for i in range(1, book.downloaded_chapters + 1):
                chapter_file = book_dir / f"ch_{i:03d}.txt"
                if chapter_file.exists():
                    async with aiofiles.open(chapter_file, "r", encoding="utf-8") as f:
                        content = await f.read()
                        lines = content.split("\n", 1)
                        # First line is the title (e.g., "Chapter 7 Call Me Yaoyao")
                        title = lines[0].strip() if lines else f"Chapter {i}"
                        # Rest of the content after the title
                        chapter_content = lines[1] if len(lines) > 1 else ""

                        chapters_data.append(
                            {"number": i, "title": title, "content": chapter_content}
                        )

            if chapters_data:
                epub_path = await self.epub_gen.generate_epub(
                    book.title, book.author, chapters_data, book.cover_url
                )
                book.epub_created_at = datetime.utcnow()
        except Exception as e:
            print(f"Error regenerating EPUB: {e}")

    async def download_new_book(self, book, session=None):
        """Download all chapters for a newly added book"""
        try:
            print(f"\n{'='*60}")
            print(f"Starting download for {book.title}...")
            print(f"{'='*60}\n")
            
            # If no session provided, create a new one
            if session is None:
                from database.db import AsyncSessionLocal
                session = AsyncSessionLocal()
                own_session = True
            else:
                own_session = False
            
            # Get all chapters
            print(f"Fetching chapters for {book.title}...")
            chapters = await scraper.get_chapters(book.novelbin_url)
            if not chapters:
                print(f"No chapters found for {book.title}")
                book.status = "error"
                await session.commit()
                if own_session:
                    await session.close()
                return
            
            print(f"Found {len(chapters)} chapters for {book.title}")
            
            # Download chapters
            print(f"Starting to download {len(chapters)} chapters...")
            await self.download_chapters(book, chapters, session)
            
            # Update book status
            book.status = "completed"
            book.total_chapters = len(chapters)
            book.last_chapter_check = datetime.utcnow()
            await session.commit()
            
            print(f"Download completed for {book.title}")
            
            # Generate EPUB
            print(f"Generating EPUB for {book.title}...")
            await self.regenerate_epub(book, session)
            print(f"EPUB generated for {book.title}")
            print(f"{'='*60}\n")
            
            if own_session:
                await session.close()
            
        except Exception as e:
            print(f"\nERROR downloading book {book.title}: {e}")
            import traceback
            traceback.print_exc()
            try:
                book.status = "error"
                await session.commit()
            except:
                pass

    async def start_background_scheduler(self):
        """Start the background task scheduler"""
        schedule.every(24).hours.do(
            lambda: asyncio.create_task(self.scan_for_new_chapters())
        )

        print("Background scheduler started")
        while True:
            schedule.run_pending()
            await asyncio.sleep(60)
