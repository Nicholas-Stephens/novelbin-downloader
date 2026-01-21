import httpx
from bs4 import BeautifulSoup
from typing import Optional, List, Dict
import re
import urllib.parse


class NovelBinScraper:
    """Scraper for fanmtl.com - working with the actual site structure"""
    
    def __init__(self):
        self.base_url = "https://www.fanmtl.com"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        }

    async def search(self, query: str) -> List[Dict]:
        """Search for books on fanmtl - supports numeric IDs, slugs, and URLs"""
        try:
            query = query.strip()
            
            async with httpx.AsyncClient(headers=self.headers, timeout=30.0) as client:
                # Check if query is a numeric ID (like 6990206)
                if query.isdigit():
                    # Direct numeric ID - try it
                    novel_url = f"{self.base_url}/novel/{query}.html"
                    response = await client.get(novel_url)
                    
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, "html.parser")
                        title_elem = soup.find("h1")
                        title = title_elem.get_text(strip=True) if title_elem else f"Novel {query}"
                        
                        return [{
                            "id": query,
                            "title": title,
                            "url": novel_url,
                            "cover_url": None,
                        }]
                    else:
                        return []
                
                # Check if query is a URL (extract numeric ID if possible)
                if query.startswith("http"):
                    # Extract ID from URL like https://www.fanmtl.com/novel/6990206.html
                    match = re.search(r'/novel/(\d+)\.html', query)
                    if match:
                        novel_id = match.group(1)
                        novel_url = f"{self.base_url}/novel/{novel_id}.html"
                        response = await client.get(novel_url)
                        
                        if response.status_code == 200:
                            soup = BeautifulSoup(response.content, "html.parser")
                            title_elem = soup.find("h1")
                            title = title_elem.get_text(strip=True) if title_elem else f"Novel {novel_id}"
                            
                            return [{
                                "id": novel_id,
                                "title": title,
                                "url": novel_url,
                                "cover_url": None,
                            }]
                    return []
                
                # Text-based search - try slug format first
                slug = query.lower().replace(" ", "-")
                novel_url = f"{self.base_url}/novel/{slug}.html"
                
                response = await client.get(novel_url)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, "html.parser")
                    title_elem = soup.find("h1")
                    title = title_elem.get_text(strip=True) if title_elem else query
                    
                    return [{
                        "id": slug,
                        "title": title,
                        "url": novel_url,
                        "cover_url": None,
                    }]
                
                # Slug didn't work - return helpful message
                # Since category pages are JS-rendered, we can't search by title
                return [{
                    "id": "not-found",
                    "title": f"'{query}' not found by name",
                    "url": None,
                    "cover_url": None,
                    "error": "Try searching by numeric ID (found on fanmtl.com URL like /novel/6990206.html)"
                }]
        except Exception as e:
            print(f"Search error: {e}")
            return []

    async def get_book_details(self, book_url: str) -> Optional[Dict]:
        """Get detailed book information"""
        try:
            async with httpx.AsyncClient(headers=self.headers, timeout=30.0) as client:
                response = await client.get(book_url)
                response.raise_for_status()

                soup = BeautifulSoup(response.content, "html.parser")

                # Extract title
                title_elem = soup.find("h1")
                title = title_elem.get_text(strip=True) if title_elem else "Unknown"

                # Extract description/synopsis
                description = "No description"
                desc_elem = soup.find("div", class_=lambda x: x and ("desc" in str(x).lower() or "summary" in str(x).lower()))
                if desc_elem:
                    description = desc_elem.get_text(separator=" ", strip=True)[:500]

                # Extract author (if available)
                author = "Unknown"
                for elem in soup.find_all(["p", "span", "div"]):
                    text = elem.get_text(strip=True)
                    if "author" in text.lower():
                        author = text.split(":")[-1].strip() if ":" in text else text
                        break

                # Try to find cover image
                cover_url = None
                img_elem = soup.find("img", class_=lambda x: x and "cover" in str(x).lower())
                if img_elem and img_elem.get("src"):
                    src = img_elem.get("src")
                    # Make absolute URL if needed
                    if not src.startswith("http"):
                        src = f"{self.base_url}{src}" if src.startswith("/") else f"{self.base_url}/{src}"
                    cover_url = src

                # Get chapter list
                chapters = await self.get_chapters(book_url)

                return {
                    "title": title,
                    "author": author,
                    "description": description,
                    "cover_url": cover_url,
                    "genres": "Novel",  # fanmtl doesn't easily expose genres
                    "total_chapters": len(chapters),
                    "chapters": chapters,
                }
        except Exception as e:
            print(f"Error getting book details: {e}")
            return None

    async def get_chapters(self, book_url: str) -> List[Dict]:
        """Get all chapters for a book"""
        try:
            async with httpx.AsyncClient(headers=self.headers, timeout=30.0) as client:
                response = await client.get(book_url)
                response.raise_for_status()

                soup = BeautifulSoup(response.content, "html.parser")
                chapters = []

                # Extract novel slug from URL
                match = re.search(r'/novel/([^/]+?)(?:\.html)?$', book_url)
                if not match:
                    return chapters
                
                novel_slug = match.group(1)

                # Look for chapter links in format /novel/{slug}_{number}.html
                chapter_links = soup.find_all("a", href=lambda x: x and f"/novel/{novel_slug}_" in str(x))

                seen_nums = set()
                for link in chapter_links:
                    try:
                        href = link.get("href")
                        chapter_title = link.get_text(strip=True)
                        
                        if not href:
                            continue
                        
                        # Extract chapter number from URL
                        num_match = re.search(rf'{novel_slug}_(\d+)', href)
                        if not num_match:
                            continue
                        
                        ch_num = int(num_match.group(1))
                        if ch_num in seen_nums:
                            continue
                        seen_nums.add(ch_num)
                        
                        # Clean up chapter title - remove dates and extra numbers
                        # Pattern: "3Chapter 3 Grumbling623 days ago" -> "Chapter 3 Grumbling"
                        # Try to extract just the chapter title part
                        cleaned_title = chapter_title
                        # Remove any "X days ago" or "X months ago" patterns
                        cleaned_title = re.sub(r'\d+\s*(days?|months?|years?|hours?)\s*ago', '', cleaned_title, flags=re.IGNORECASE)
                        # Remove leading numbers that aren't part of "Chapter"
                        cleaned_title = re.sub(r'^[\d\s]+(?=Chapter)', '', cleaned_title)
                        cleaned_title = cleaned_title.strip()
                        
                        # Make absolute URL if needed
                        if not href.startswith("http"):
                            href = f"{self.base_url}{href}" if href.startswith("/") else f"{self.base_url}/{href}"
                        
                        chapters.append({
                            "number": ch_num,
                            "title": cleaned_title if cleaned_title else f"Chapter {ch_num}",
                            "url": href,
                        })
                    except Exception as e:
                        print(f"Error parsing chapter: {e}")
                        continue

                # Try to find missing chapters by constructing URLs directly
                # But do it more efficiently - sample a few to see if gap chapters exist
                if chapters:
                    min_ch = min(c["number"] for c in chapters)
                    max_ch = max(c["number"] for c in chapters)
                    
                    if max_ch - min_ch > len(chapters) + 10:  # There's likely a gap
                        print(f"Found potential gap. Checking for missing chapters...")
                        
                        # Find the actual gaps
                        all_existing = set(c["number"] for c in chapters)
                        gaps = []
                        
                        current_gap_start = None
                        for i in range(min_ch, max_ch + 1):
                            if i not in all_existing:
                                if current_gap_start is None:
                                    current_gap_start = i
                            else:
                                if current_gap_start is not None:
                                    gaps.append((current_gap_start, i - 1))
                                    current_gap_start = None
                        
                        # For each gap, sample a few chapters to see if they exist
                        for gap_start, gap_end in gaps:
                            print(f"Gap detected: {gap_start}-{gap_end}. Sampling...")
                            # Sample every 50th chapter in the gap
                            sample_size = max(1, (gap_end - gap_start) // 10)
                            
                            for ch_num in range(gap_start, gap_end + 1, max(1, sample_size)):
                                test_url = f"{self.base_url}/novel/{novel_slug}_{ch_num}.html"
                                try:
                                    test_response = await client.get(test_url, timeout=3.0)
                                    if test_response.status_code == 200:
                                        # Found one, so scan the entire gap
                                        print(f"Chapter {ch_num} exists. Scanning entire gap {gap_start}-{gap_end}...")
                                        for full_ch_num in range(gap_start, gap_end + 1):
                                            if full_ch_num not in all_existing:
                                                test_url2 = f"{self.base_url}/novel/{novel_slug}_{full_ch_num}.html"
                                                try:
                                                    test_response2 = await client.get(test_url2, timeout=3.0)
                                                    if test_response2.status_code == 200:
                                                        seen_nums.add(full_ch_num)
                                                        chapters.append({
                                                            "number": full_ch_num,
                                                            "title": f"Chapter {full_ch_num}",
                                                            "url": test_url2,
                                                        })
                                                except Exception:
                                                    pass
                                        break
                                except Exception:
                                    pass

                # Sort by chapter number
                chapters.sort(key=lambda x: x["number"])
                return chapters
        except Exception as e:
            print(f"Error getting chapters: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def get_chapter_content(self, chapter_url: str) -> Optional[str]:
        """Get the actual chapter content with retry logic"""
        import asyncio
        
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(headers=self.headers, timeout=30.0) as client:
                    response = await client.get(chapter_url)
                    response.raise_for_status()

                    soup = BeautifulSoup(response.content, "html.parser")

                    # Try different selectors for chapter content
                    content = None
                    
                    # Look for common content containers
                    for selector_class in ["chapter-content", "content", "article-content", "post-content", "entry-content"]:
                        content_div = soup.find("div", class_=lambda x: x and selector_class in str(x).lower())
                        if content_div:
                            text = content_div.get_text(separator="\n", strip=True)
                            if len(text) > 500:
                                content = text
                                break

                    # If not found, look for the largest reasonable text block
                    if not content:
                        all_divs = soup.find_all("div")
                        largest = None
                        largest_size = 0

                        for div in all_divs:
                            # Skip navigation, header, footer elements
                            classes = " ".join(div.get("class", []))
                            if any(x in classes.lower() for x in ["nav", "menu", "footer", "header", "sidebar", "ads"]):
                                continue
                            
                            text = div.get_text(strip=True)
                            if 1000 < len(text) < 100000:  # Reasonable chapter size
                                if len(text) > largest_size:
                                    largest = text
                                    largest_size = len(text)

                        if largest:
                            content = largest

                    return content if content else None
            except Exception as e:
                if attempt < max_retries - 1:
                    # Wait before retrying
                    await asyncio.sleep(retry_delay * (attempt + 1))
                    continue
                else:
                    print(f"Error getting chapter content after {max_retries} attempts: {e}")
                    return None

    async def get_popular_books(self, page: int = 1) -> List[Dict]:
        """Get popular/trending books"""
        try:
            # fanmtl might have a trending page
            url = f"{self.base_url}/novel"  # Main novel listing page
            
            async with httpx.AsyncClient(headers=self.headers, timeout=30.0) as client:
                response = await client.get(url)
                response.raise_for_status()

                soup = BeautifulSoup(response.content, "html.parser")
                results = []

                # Look for novel links
                novel_links = soup.find_all("a", href=lambda x: x and "/novel/" in str(x))

                seen = set()
                for link in novel_links:
                    try:
                        href = link.get("href")
                        if not href or "/novel/" not in href:
                            continue
                        
                        match = re.search(r'/novel/([^/]+?)(?:_\d+)?\.html', href)
                        if not match:
                            continue
                        
                        novel_slug = match.group(1)
                        if novel_slug in seen:
                            continue
                        seen.add(novel_slug)
                        
                        title = link.get_text(strip=True)
                        if not title or len(title) < 2:
                            continue
                        
                        novel_url = f"{self.base_url}/novel/{novel_slug}.html"
                        
                        results.append({
                            "id": novel_slug,
                            "title": title,
                            "url": novel_url,
                            "cover_url": None,
                        })
                        
                        if len(results) >= 30:
                            break
                    except Exception as e:
                        print(f"Error parsing item: {e}")
                        continue

                return results
        except Exception as e:
            print(f"Error getting popular books: {e}")
            return []


scraper = NovelBinScraper()
