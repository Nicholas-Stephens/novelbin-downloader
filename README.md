# NovelBin Downloader

A modern web UI for downloading novels from NovelBin.com with Overseerr-like interface and persistent storage.

## Features

- 📚 **Search & Browse**: Search for novels on NovelBin and browse trending titles
- ⬇️ **Download Management**: Download complete novels with all chapters
- 💾 **Persistent Storage**: Save chapters as TXT files with automatic organization
- 📖 **EPUB Generation**: Automatically convert downloaded chapters to EPUB format
- 🔄 **Auto Update**: Scan for new chapters every 24 hours and update EPUB files
- 🎨 **Modern UI**: Overseerr-like web interface built with Vue.js
- 🐳 **Docker Ready**: Easy deployment with Docker Compose for Unraid

## Project Structure

```
NovelBin Downloader/
├── backend/
│   ├── main.py           # FastAPI application entry point
│   ├── requirements.txt   # Python dependencies
│   ├── app/
│   │   ├── api/
│   │   │   └── books.py  # API endpoints for books
│   │   └── core/
│   │       ├── scraper.py           # NovelBin web scraper
│   │       ├── epub_generator.py    # EPUB creation
│   │       └── background_tasks.py  # 24h chapter scanning
│   └── database/
│       ├── models.py     # SQLAlchemy models
│       └── db.py         # Database connection
├── frontend/
│   ├── index.html        # Main HTML
│   ├── app.js            # Vue.js application
│   └── style.css         # Styling
├── Dockerfile            # Container image definition
├── docker-compose.yml    # Docker Compose configuration
└── README.md
```

## Installation

### Option 1: Docker Compose (Recommended for Unraid)

1. Clone/download this repository
2. Create directories for persistent storage:
   ```bash
   mkdir -p downloads epubs data
   ```
3. Run with Docker Compose:
   ```bash
   docker-compose up -d
   ```
4. Access the web UI at `http://localhost:8000`

### Option 2: Local Development

1. Install Python 3.11+
2. Install dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
3. Run the application:
   ```bash
   cd backend
   uvicorn main:app --reload
   ```
4. Open `http://localhost:8000` in your browser

## Usage

### Searching for Books
1. Go to the **Search** tab
2. Enter the book title and click Search
3. Click **Add to Library** to download

### Managing Your Library
- View all downloaded books in **My Library**
- Sort by: Recently Updated, Newest Added, Most Chapters, or Most Popular
- Track download progress for each book
- Delete books you no longer need

### Trending Books
- Check the **Trending** tab to see popular novels
- Add trending books to your library

## Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
DOWNLOAD_DIR=./downloads
EPUB_DIR=./epubs
DATABASE_URL=sqlite+aiosqlite:///./novelbin.db
DEBUG=False
```

### Docker Compose Settings

Edit `docker-compose.yml` to:
- Change port (default: 8000)
- Adjust volume mounts for Unraid
- Modify restart policy
- Add additional networks if needed

## Komga Integration

1. Set your `epubs` volume to `/path/to/komga/library`
2. EPUBs are automatically created and updated in that directory
3. Komga will detect and catalog them automatically

## API Endpoints

### Books
- `GET /api/books` - Get all books with sorting/filtering
- `GET /api/books/{book_id}` - Get book details
- `GET /api/books/search?q=query` - Search for books
- `GET /api/books/popular?page=1` - Get trending books
- `POST /api/books/request/{book_id}` - Request a book for download
- `DELETE /api/books/{book_id}` - Delete a book

### Health
- `GET /health` - Health check endpoint

## Database Schema

### Books Table
- `id`: Unique book identifier
- `title`: Book title
- `author`: Author name
- `description`: Book description
- `cover_url`: Cover image URL
- `novelbin_url`: Link to NovelBin page
- `total_chapters`: Total chapters available
- `downloaded_chapters`: Chapters downloaded
- `status`: downloading/completed/pending
- `genre`: Book genre/tags
- `updated_at`: Last update time
- `epub_created_at`: Last EPUB generation time

### Chapters Table
- `id`: Chapter identifier
- `book_id`: Parent book ID
- `chapter_number`: Chapter number
- `title`: Chapter title
- `content_file`: Path to TXT file
- `downloaded`: Download status

## Background Tasks

The system automatically:
- Scans all downloaded books every 24 hours
- Detects new chapters on NovelBin
- Downloads new chapters automatically
- Regenerates EPUB files with updated content
- Updates the database with latest information

## Troubleshooting

### NovelBin Scraper Issues
If the scraper fails to fetch data:
1. Check if NovelBin.com is accessible
2. Verify your internet connection
3. Check application logs for specific errors
4. The scraper may need updates if NovelBin changes their HTML structure

### Database Issues
1. Remove `data/novelbin.db` to reset the database
2. Restart the container: `docker-compose restart`

### Docker Issues
```bash
# View logs
docker-compose logs -f novelbin-downloader

# Restart service
docker-compose restart

# Rebuild image
docker-compose build --no-cache

# Full reset
docker-compose down -v
docker-compose up -d
```

## Performance Tips

- Run on an SSD for better performance
- Set up a cron job for regular backups of your `downloads` and `epubs` directories
- Monitor disk space for large libraries
- Consider increasing chapter scan interval if you have >100 books

## Known Limitations

- Single-user application (no authentication)
- NovelBin scraper may break if their website structure changes
- Chapter scanning runs sequentially (may be slow with 100+ books)

## Future Enhancements

- [ ] Multi-user support with accounts
- [ ] Search by tags/genres
- [ ] Better error handling for scraping
- [ ] Batch operations
- [ ] Mobile app
- [ ] Chapter-level download control
- [ ] Custom CSS for chapters
- [ ] Integration with other novel sources

## Support

For issues or suggestions, check the logs:
```bash
docker-compose logs novelbin-downloader
```

## License

This project is provided as-is for personal use.

## Disclaimer

This tool is for personal, non-commercial use only. Respect copyright and terms of service of any websites you're scraping. The author is not responsible for misuse or legal issues.
