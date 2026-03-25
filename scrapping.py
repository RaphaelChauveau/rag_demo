import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import os
import json
from datetime import datetime
import re

# Language whitelist - only process these languages
ALLOWED_LANGUAGES = {"en"}


def clean_text(html_content: str) -> str:
    """Extract clean text from HTML content, focusing on article elements."""
    soup = BeautifulSoup(html_content, "html.parser")

    # Find all elements that have "article" as one of their classes
    article_elements = soup.select(".article")

    if not article_elements:
        # Fallback: if no "article" class found, return empty string
        return ""

    all_text_lines = []

    for article in article_elements:
        # Remove script and style elements within the article
        for script in article.select("script, style"):
            script.extract()

        # Remove related articles sections
        for related in article.select(".related_articles"):
            related.extract()

        # Remove avatar elements
        for avatar in article.select(".avatar"):
            avatar.extract()

        # Get text with separators between HTML elements
        article_text = article.get_text(separator="\n")

        # Clean up lines and remove empty ones
        for line in article_text.splitlines():
            cleaned_line = line.strip()
            if cleaned_line:
                all_text_lines.append(cleaned_line)

    return "\n".join(all_text_lines)


def get_domain(url: str) -> str:
    """Extract domain from URL."""
    return urlparse(url).netloc


def extract_article_id(url: str) -> str | None:
    """Extract numeric ID from article URLs."""
    import re

    # Match both formats: /123456- and /articles/123456
    match = re.search(r"/(?:articles/)?(\d+)(?:-|$|/)", url)
    return match.group(1) if match else None


def extract_language(url: str) -> str | None:
    """Extract language code from URL path."""
    parsed = urlparse(url)
    path_parts = parsed.path.strip("/").split("/")
    # Language is typically the first path segment (e.g., /en/, /fr/)
    if path_parts and len(path_parts[0]) == 2 and path_parts[0].isalpha():
        return path_parts[0]
    return None


def clean_title(title: str | None) -> str | None:
    """Remove common suffixes from page titles."""
    if not title:
        return title

    # Remove the Partoo Help Center suffix
    suffix = " | Partoo - Help Center"
    if title.endswith(suffix):
        return title[: -len(suffix)].strip()

    return title


def create_safe_filename(url: str) -> str:
    """Create a safe filename from URL, preferring language_articleID format."""
    # Try to extract numeric ID and language first
    article_id = extract_article_id(url)
    language = extract_language(url)

    if article_id and language:
        return f"{language}_{article_id}.txt"
    elif article_id:
        return f"{article_id}.txt"

    # Fallback to original safe filename logic
    safe_name = re.sub(r"https?://", "", url)
    safe_name = re.sub(r'[<>:"/\\|?*]', "_", safe_name)
    safe_name = re.sub(r"_{2,}", "_", safe_name)
    safe_name = safe_name.strip("_")

    if len(safe_name) > 100:
        safe_name = safe_name[:100]

    return safe_name + ".txt"


def save_page_content(url: str, content: str, output_dir: str) -> str | None:
    """Save page content to a text file and return filename."""
    filename = create_safe_filename(url)
    filepath = os.path.join(output_dir, filename)

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return filename
    except Exception as e:
        print(f"Error saving {filename}: {e}")
        return None


def scrape_page(url: str, base_domain: str) -> tuple[str | None, list[str], str | None]:
    """Scrape a single page and return text content, found links, and page title."""
    try:
        time.sleep(0.1)  # Be respectful to the server

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(response.content, "html.parser")

        # Extract page title
        title_tag = soup.find("title")
        page_title = title_tag.get_text().strip() if title_tag else None

        # Extract text content
        text_content = clean_text(response.content.decode("utf-8", errors="ignore"))

        # Find links
        links = []
        for link in soup.find_all("a", href=True):
            href = link["href"]
            absolute_url = urljoin(url, href)

            # Remove hash fragments from URL
            parsed_url = urlparse(absolute_url)
            clean_url = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}"
            if parsed_url.query:
                clean_url += f"?{parsed_url.query}"

            # Only include links from the same domain
            if get_domain(clean_url) == base_domain:
                links.append(clean_url)

        return text_content, links, page_title

    except requests.RequestException as e:
        print(f"Error scraping {url}: {e}")
        return None, [], None


def save_metadata(metadata: dict, output_dir: str) -> None:
    """Save metadata to JSON file."""
    metadata_file = os.path.join(output_dir, "metadata.json")
    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)


def process_page(
    url: str, base_domain: str, output_dir: str
) -> tuple[dict | None, list[str]]:
    """Process a single page and return metadata and new URLs."""
    # Extract language first to check if we should process this page
    language = extract_language(url)
    if language and language not in ALLOWED_LANGUAGES:
        # Skip pages not in allowed languages, but still return found links
        _, found_links, _ = scrape_page(url, base_domain)
        return None, found_links

    text_content, found_links, page_title = scrape_page(url, base_domain)

    if text_content:
        filename = save_page_content(url, text_content, output_dir)
        if filename:
            # Extract article ID and language for metadata
            article_id = extract_article_id(url)
            language = extract_language(url)

            # Only save metadata when we have both content and successful file save
            metadata = {
                "filename": filename,
                "scraped_at": datetime.now().isoformat(),
                "url": url,
                "article_id": article_id,
                "language": language,
                "title": clean_title(page_title),
                "text_length": len(text_content),
                "links_found": len(found_links),
                "status": "success",
            }
            return metadata, found_links

    # No metadata saved if no content or file save failed
    return None, found_links


def crawl_website(starting_url: str, output_dir: str) -> dict:
    """Crawl a website from the starting URL and save all pages."""
    base_domain = get_domain(starting_url)
    os.makedirs(output_dir, exist_ok=True)

    visited_urls = {starting_url}
    urls_to_visit = [starting_url]
    all_metadata = {}

    print(f"Starting crawl from: {starting_url}")

    max_pages = 1000
    while urls_to_visit:
        if max_pages == 0:
            print("Reached maximum page limit. Stopping crawl.")
            break
        max_pages -= 1

        current_url = urls_to_visit.pop(0)
        print(f"Processing: {current_url}")

        metadata, found_links = process_page(current_url, base_domain, output_dir)

        # Only add metadata if it exists (successful processing)
        if metadata:
            # Use filename as key instead of URL
            all_metadata[metadata["filename"]] = metadata

        # Add new URLs to visit queue
        new_urls = 0
        for link in found_links:
            if link not in visited_urls:
                visited_urls.add(link)
                urls_to_visit.append(link)
                new_urls += 1

        if new_urls > 0:
            print(f"  Found {new_urls} new URLs")

    return all_metadata


def main():
    """Main function to run the web scraper."""

    starting_url = "https://help.partoo.co/en/"
    output_dir = "documents"

    # Run the crawl
    metadata = crawl_website(starting_url, output_dir)

    # Save metadata
    save_metadata(metadata, output_dir)

    # Print summary
    successful = sum(1 for m in metadata.values() if m["status"] == "success")
    failed = sum(1 for m in metadata.values() if m["status"] == "failed")

    print(f"\nCrawl completed!")
    print(f"Pages processed: {len(metadata)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Output directory: {output_dir}")


if __name__ == "__main__":
    main()
