import os
from pathlib import Path
from datetime import datetime
from ebooklib import epub
from PIL import Image
import io
import httpx


class EPUBGenerator:
    def __init__(self, output_dir: str = "./epubs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def generate_epub(
        self,
        title: str,
        author: str,
        chapters: list,
        cover_url: str = None,
        description: str = None,
    ) -> str:
        """
        Generate an EPUB file from chapters.
        
        chapters should be a list of dicts: 
        {
            "title": "Chapter 1",
            "content": "Chapter content here",
            "number": 1
        }
        """
        try:
            book = epub.EpubBook()

            # Set metadata
            book.set_identifier(title.replace(" ", "_").lower())
            book.set_title(title)
            book.set_language("en")

            author_name = author if author != "Unknown" else "Anonymous"
            book.add_author(author_name)

            # Add cover image if available
            if cover_url:
                try:
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        img_response = await client.get(cover_url)
                        if img_response.status_code == 200:
                            img = Image.open(io.BytesIO(img_response.content))
                            img_data = io.BytesIO()
                            img.save(img_data, format="JPEG")
                            img_data.seek(0)

                            cover = epub.EpubImage()
                            cover.file_name = "cover.jpg"
                            cover.content = img_data.read()
                            book.set_cover("cover.jpg", cover.content)
                except Exception as e:
                    print(f"Could not download cover image: {e}")

            # Create chapters
            epub_chapters = []
            for chapter_data in chapters:
                c = epub.EpubHtml()
                c.file_name = f"chap_{chapter_data['number']:03d}.xhtml"
                c.title = chapter_data["title"]
                
                # Format content
                content = chapter_data["content"].replace("\n", "<br/>\n")
                c.content = f"<h1>{chapter_data['title']}</h1><p>{content}</p>"
                
                book.add_item(c)
                epub_chapters.append(c)

            # Add Table of Contents
            book.toc = tuple(epub_chapters)

            # Add Navigation Files
            book.add_item(epub.EpubNcx())
            book.add_item(epub.EpubNav())

            # Define CSS
            style = epub.EpubItem()
            style.file_name = "style/style.css"
            style.media_type = "text/css"
            style.content = """
            body { font-family: serif; }
            h1 { text-align: center; margin: 2em 0; }
            p { text-align: justify; text-indent: 1em; }
            """
            book.add_item(style)

            # Create spine
            book.spine = ["nav"] + epub_chapters

            # Write EPUB file
            safe_title = "".join(
                c for c in title if c.isalnum() or c in (" ", "-", "_")
            ).strip()
            epub_filename = f"{safe_title}.epub"
            epub_path = self.output_dir / epub_filename

            epub.write_epub(str(epub_path), book, {})
            print(f"EPUB created: {epub_path}")
            return str(epub_path)

        except Exception as e:
            print(f"Error generating EPUB: {e}")
            return None
