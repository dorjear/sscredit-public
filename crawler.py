import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import os

def download_image(image_url, folder="imgs"):
    try:
        response = requests.get(image_url, stream=True)
        response.raise_for_status()
        
        # Extract filename from URL
        parsed_url = urlparse(image_url)
        filename = os.path.basename(parsed_url.path)
        if not filename:
            filename = "image_" + str(hash(image_url)) + ".png" # Fallback if no filename in URL

        filepath = os.path.join(folder, filename)
        
        with open(filepath, 'wb') as out_file:
            for chunk in response.iter_content(chunk_size=8192):
                out_file.write(chunk)
        print(f"Downloaded: {filepath}")
        return filepath
    except requests.exceptions.RequestException as e:
        print(f"Error downloading {image_url}: {e}")
        return None

def crawl_website(base_url):
    visited_urls = set()
    urls_to_visit = [base_url]
    all_content = {}
    
    while urls_to_visit:
        current_url = urls_to_visit.pop(0)
        
        if current_url in visited_urls:
            continue
            
        print(f"Crawling: {current_url}")
        visited_urls.add(current_url)
        
        try:
            response = requests.get(current_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            all_content[current_url] = soup.prettify() # Store HTML content
            
            # Extract and download images
            for img in soup.find_all('img', src=True):
                img_url = urljoin(current_url, img['src'])
                downloaded_path = download_image(img_url)
                if downloaded_path:
                    img['src'] = os.path.relpath(downloaded_path, os.path.dirname(os.path.abspath(__file__)))

            # Extract and enqueue new links
            for a_tag in soup.find_all('a', href=True):
                href = a_tag['href']
                full_url = urljoin(current_url, href)
                
                # Only follow links within the same domain
                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                    if full_url not in visited_urls and full_url not in urls_to_visit:
                        urls_to_visit.append(full_url)
                        
        except requests.exceptions.RequestException as e:
            print(f"Error crawling {current_url}: {e}")
            
    return all_content

if __name__ == "__main__":
    target_url = "https://www.sscredit.com.au/"
    crawled_data = crawl_website(target_url)
    
    # Save crawled HTML content to markdown files for review
    for url, content in crawled_data.items():
        filename = url.replace('https://', '').replace('http://', '').replace('/', '_').replace('.', '_') + ".md"
        with open(os.path.join("imgs", filename), "w", encoding="utf-8") as f:
            f.write(f"# {url}\n\n```html\n{content}\n```")
    print("Crawling finished. HTML content saved to markdown files in imgs folder.")