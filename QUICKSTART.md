# 🚀 Quick Start Guide - NovelBin Downloader

## Prerequisites

Before you start, make sure you have:
- **Docker Desktop** installed ([Download](https://www.docker.com/products/docker-desktop))
- **At least 2GB free disk space** (more depending on how many books you plan to download)
- Internet connection

## Windows Setup (Recommended)

### Step 1: Quick Start
1. Navigate to your NovelBin Downloader folder
2. Double-click **`setup.bat`**
3. Wait for Docker containers to start (3-5 minutes first time)
4. Once complete, you'll see:
   ```
   Web UI: http://localhost:8000
   ```

### Step 2: Open the Web UI
1. Open your browser
2. Go to: `http://localhost:8000`
3. You should see the beautiful NovelBin Downloader interface

### Step 3: Start Using It!
- **Search Tab**: Find novels to download
- **My Library**: View all your downloaded books
- **Trending**: See popular novels

## Linux/Mac Setup

### Step 1: Make Script Executable
```bash
chmod +x setup.sh
```

### Step 2: Run Setup
```bash
./setup.sh
```

### Step 3: Open Web UI
Open browser and go to: `http://localhost:8000`

## Manual Docker Setup (All Platforms)

If the setup scripts don't work, you can manually start:

```bash
# Create directories
mkdir downloads epubs data

# Start the application
docker-compose up -d

# View logs
docker-compose logs -f novelbin-downloader
```

## First Time Usage Guide

### Searching for Books

1. Click **Search** tab
2. Enter a book title (e.g., "Adorable Food Goddess")
3. Click **🔍 Search**
4. Click **➕ Add to Library** on the book you want
5. Book will start downloading automatically!

### Monitoring Downloads

1. Go to **My Library** tab
2. You can see:
   - Download progress (how many chapters downloaded)
   - Book status (downloading, completed, etc.)
   - Estimated completion

### Checking Trending Books

1. Click **🔥 Trending** button
2. Browse popular novels
3. Click **➕ Add to Library** to download any

### Sorting Your Library

In **My Library**, use the **Sort by** dropdown to organize by:
- Recently Updated
- Newest Added
- Most Chapters
- Most Popular

## File Organization

After starting the application, these folders are created:

```
NovelBin Downloader/
├── downloads/     ← Chapter TXT files organized by book name
├── epubs/         ← Generated EPUB files (link to Komga)
└── data/          ← Database storage
```

### Example Structure:
```
downloads/
├── Adorable Food Goddess/
│   ├── ch_001.txt
│   ├── ch_002.txt
│   └── ch_003.txt
└── Another Novel/
    ├── ch_001.txt
    └── ch_002.txt

epubs/
├── Adorable Food Goddess.epub  ← Ready for Komga
└── Another Novel.epub
```

## Komga Integration

To use your EPUBs with Komga on Unraid:

1. **In Unraid**: Create a share or folder where you want books
2. **In docker-compose.yml**: Update the epubs volume:
   ```yaml
   volumes:
     - /mnt/user/books:/app/epubs  # Change to your Komga library path
   ```
3. **Restart the container**:
   ```bash
   docker-compose restart
   ```
4. **In Komga**: Add the library path
5. **Done!** New EPUBs appear automatically in Komga

## Common Commands

### Stop the Application
```bash
docker-compose down
```

### View Logs
```bash
docker-compose logs -f novelbin-downloader
```

### Restart
```bash
docker-compose restart
```

### Check Status
```bash
docker-compose ps
```

### Clean Up Everything
```bash
docker-compose down -v
```

## Automatic Chapter Updates

The system automatically:
- Scans every 24 hours for new chapters
- Downloads any new chapters
- Regenerates EPUB files
- Updates your library

**No manual action needed!** ✨

## Troubleshooting

### "Port 8000 already in use"
Change the port in `docker-compose.yml`:
```yaml
ports:
  - "8001:8000"  # Now use http://localhost:8001
```

### "Cannot connect to Docker daemon"
- Make sure **Docker Desktop is running**
- On Windows/Mac, look for Docker icon in system tray
- Start it if not running

### "Scraper not finding books"
- NovelBin.com website might be temporarily down
- Check if you can access novelbin.com in your browser
- Wait a few minutes and try again

### "Takes too long to download"
- Initial download of all chapters takes time
- First chapter scan runs when application starts
- Be patient on first run, subsequent updates are faster

### "WebUI won't load"
```bash
# Check logs
docker-compose logs novelbin-downloader

# Restart
docker-compose restart

# If still broken
docker-compose down
docker-compose up -d
```

## API Access (For Power Users)

Once running, access the API documentation:
```
http://localhost:8000/docs
```

This shows all available API endpoints you can use for automation!

## Performance Tips

1. **Run on SSD**: Much faster than HDD
2. **Don't open huge books in browser**: Some browsers struggle with large libraries
3. **Backup regularly**: Copy your `downloads` and `epubs` folders periodically
4. **Monitor disk space**: Keep an eye on storage usage

## Next Steps

1. ✅ Start the app with setup.bat/setup.sh
2. ✅ Search for your first book
3. ✅ Wait for download to complete
4. ✅ Check the generated EPUB file
5. ✅ (Optional) Configure Komga integration
6. ✅ Enjoy your books! 📚

## Getting Help

If you encounter issues:

1. Check the logs:
   ```bash
   docker-compose logs novelbin-downloader
   ```

2. Make sure Docker is running

3. Try restarting:
   ```bash
   docker-compose restart
   ```

4. Check internet connection

5. Verify NovelBin.com is accessible

## Enjoy! 🎉

Your personal novel library is now ready to use. Happy reading! 📚✨

---

**Questions or improvements?** The code is fully commented and modular, so feel free to customize!
