#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NEMESIS CMS DETECTOR Tool
Nemesis
"""

import requests
import argparse
import threading
import queue
import time
import re
import os
import json
from urllib.parse import urljoin
from colorama import init, Fore, Style
from collections import defaultdict
import hashlib

        
init(autoreset=True)

class NemesisCMSDetector:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Nemesis-CMS-Detector/3.0 (+https://github.com/MataKucing-OFC)'
        })
        self.session.timeout = 10
        
        
        self.cms_patterns = {
            'WordPress': [
                {'path': '/wp-admin/', 'regex': r'wp-content|wp-includes|WordPress'},
                {'path': '/wp-content/', 'regex': None},
                {'path': '/wp-login.php', 'regex': None},
                {'path': '/readme.html', 'regex': r'WordPress'},
                {'path': '/xmlrpc.php', 'regex': None},
                {'path': '/wp-json/', 'regex': r'WordPress'}
            ],
            'Joomla': [
                {'path': '/administrator/', 'regex': r'Joomla'},
                {'path': '/media/system/', 'regex': None},
                {'path': '/media/com_/', 'regex': None},
                {'path': '/templates/system/', 'regex': None},
                {'path': '/components/com_content/', 'regex': None},
                {'path': '/index.php?option=com_content', 'regex': r'Joomla'}
            ],
            'Drupal': [
                {'path': '/sites/all/', 'regex': None},
                {'path': '/modules/', 'regex': r'Drupal'},
                {'path': '/themes/', 'regex': None},
                {'path': '/misc/drupal.js', 'regex': r'Drupal'},
                {'path': '/core/misc/drupal.js', 'regex': r'Drupal'},
                {'path': '/user/login', 'regex': r'Drupal'}
            ],
            'Magento': [
                {'path': '/media/css/', 'regex': r'Magento'},
                {'path': '/js/mage/', 'regex': None},
                {'path': '/skin/frontend/', 'regex': None},
                {'path': '/app/etc/local.xml', 'regex': None},
                {'path': '/admin/', 'regex': r'Magento'}
            ],
            'Shopify': [
                {'path': '/admin', 'regex': r'shopify'},
                {'path': '/cdn/shop/', 'regex': None},
                {'path': '/apps/shopify/', 'regex': None},
                {'path': '/shopify_stats.js', 'regex': None},
                {'path': '/cart.js', 'regex': r'shopify'}
            ],
            'PrestaShop': [
                {'path': '/modules/', 'regex': r'PrestaShop'},
                {'path': '/themes/', 'regex': None},
                {'path': '/js/tools.js', 'regex': r'PrestaShop'},
                {'path': '/admin/', 'regex': None},
                {'path': '/index.php?controller=admin', 'regex': r'PrestaShop'}
            ],
            'OpenCart': [
                {'path': '/admin/', 'regex': r'OpenCart'},
                {'path': '/catalog/', 'regex': None},
                {'path': '/system/', 'regex': None},
                {'path': '/image/cache/', 'regex': None},
                {'path': '/index.php?route=common/home', 'regex': r'OpenCart'}
            ],
            'Laravel': [
                {'path': '/public/index.php', 'regex': r'Laravel'},
                {'path': '/vendor/laravel/', 'regex': None},
                {'path': '/.env', 'regex': None},
                {'path': '/storage/', 'regex': None}
            ],
            'Django': [
                {'path': '/admin/', 'regex': r'Django'},
                {'path': '/static/admin/', 'regex': None},
                {'path': '/accounts/login/', 'regex': r'Django'}
            ],
            'Wix': [
                {'path': '/_api/', 'regex': r'wix'},
                {'path': '/wix/', 'regex': None},
                {'path': '/maintenance.html', 'regex': r'Wix'}
            ],
            'Squarespace': [
                {'path': '/squarespace/', 'regex': None},
                {'path': '/template/', 'regex': r'Squarespace'},
                {'path': '/config/', 'regex': r'Squarespace'}
            ],
            'Ghost': [
                {'path': '/ghost/', 'regex': None},
                {'path': '/assets/built/', 'regex': r'Ghost'},
                {'path': '/ghost/api/', 'regex': None}
            ],
            'Webflow': [
                {'path': '/webflow/', 'regex': None},
                {'path': '/assets/webflow/', 'regex': None},
                {'path': '/css/webflow.css', 'regex': r'Webflow'}
            ],
            'Typo3': [
                {'path': '/typo3/', 'regex': None},
                {'path': '/typo3temp/', 'regex': None},
                {'path': '/typo3conf/', 'regex': None}
            ],
            'Concrete5': [
                {'path': '/concrete/', 'regex': None},
                {'path': '/packages/', 'regex': r'concrete5'},
                {'path': '/index.php/dashboard', 'regex': r'Concrete5'}
            ],
            'CMS Made Simple': [
                {'path': '/admin/', 'regex': r'CMS Made Simple'},
                {'path': '/modules/', 'regex': None},
                {'path': '/lib/', 'regex': r'CMS Made Simple'}
            ],
            'Bitrix': [
                {'path': '/bitrix/', 'regex': None},
                {'path': '/bitrix/admin/', 'regex': r'Bitrix'},
                {'path': '/bitrix/js/', 'regex': None}
            ],
            'vBulletin': [
                {'path': '/forum/', 'regex': r'vBulletin'},
                {'path': '/admincp/', 'regex': None},
                {'path': '/clientscript/', 'regex': r'vBulletin'}
            ],
            'phpBB': [
                {'path': '/forum/', 'regex': r'phpBB'},
                {'path': '/adm/', 'regex': None},
                {'path': '/styles/', 'regex': r'phpBB'}
            ],
            'MediaWiki': [
                {'path': '/wiki/', 'regex': r'MediaWiki'},
                {'path': '/w/', 'regex': None},
                {'path': '/api.php', 'regex': r'MediaWiki'}
            ]
        }
        
        
        self.meta_patterns = {
            'WordPress': r'content="WordPress',
            'Joomla': r'content="Joomla',
            'Drupal': r'content="Drupal',
            'Magento': r'content="Magento',
            'Shopify': r'content="Shopify',
            'PrestaShop': r'content="PrestaShop',
            'OpenCart': r'content="OpenCart',
            'Laravel': r'content="Laravel',
            'Django': r'content="Django',
            'Bitrix': r'content="Bitrix',
            'vBulletin': r'content="vBulletin',
            'phpBB': r'content="phpBB',
            'MediaWiki': r'content="MediaWiki'
        }

    def normalize_url(self, url):
               
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
        return url.rstrip('/')

    def check_meta_tags(self, response_text):
                
        for cms, pattern in self.meta_patterns.items():
            if re.search(pattern, response_text, re.IGNORECASE):
                return cms
        return None

    def check_response(self, url, cms_name, pattern):
              
        try:
            full_url = urljoin(url, pattern['path'])
            response = self.session.get(full_url, allow_redirects=True, timeout=8)
            
            if response.status_code == 200:
                if pattern['regex']:
                    if re.search(pattern['regex'], response.text, re.IGNORECASE):
                        return True
                else:
                            
                    return True
        except:
            pass
        return False

    def detect_cms(self, url):
               
        url = self.normalize_url(url)
        detected_cms = []
        
        try:
                   
            response = self.session.get(url, allow_redirects=True, timeout=15)
            response_text = response.text
            
                    
            meta_cms = self.check_meta_tags(response_text)
            if meta_cms:
                detected_cms.append(meta_cms)
            
                   
            html_signatures = {
                'WordPress': r'wp-content|wp-includes|WordPress',
                'Joomla': r'Joomla|com_content|com_users',
                'Drupal': r'Drupal|sites/all|modules/',
                'Magento': r'Magento|skin/frontend|/media/',
                'Shopify': r'shopify|cdn.shopify.com',
                'PrestaShop': r'PrestaShop|prestashop',
                'OpenCart': r'OpenCart|index.php?route=',
                'Laravel': r'Laravel|X-CSRF-TOKEN',
                'Django': r'csrfmiddlewaretoken|Django',
                'Wix': r'wix-|static.parastorage.com',
                'Squarespace': r'squarespace|static1.squarespace.com',
                'Ghost': r'ghost|Ghost',
                'Webflow': r'webflow|assets-webflow',
                'Typo3': r'typo3|TYPO3',
                'Concrete5': r'concrete5|ConcreteCMS',
                'CMS Made Simple': r'CMS Made Simple|cmsmadesimple',
                'Bitrix': r'bitrix|Bitrix',
                'vBulletin': r'vBulletin|vb_',
                'phpBB': r'phpBB|styles/prosilver',
                'MediaWiki': r'MediaWiki|mw-'
            }
            
            for cms, pattern in html_signatures.items():
                if re.search(pattern, response_text, re.IGNORECASE):
                    if cms not in detected_cms:
                        detected_cms.append(cms)
            
                   
            for cms_name, patterns in self.cms_patterns.items():
                if cms_name in detected_cms:
                    continue
                    
                for pattern in patterns:
                    if self.check_response(url, cms_name, pattern):
                        if cms_name not in detected_cms:
                            detected_cms.append(cms_name)
                        break
            
                    
            generator_match = re.search(r'<meta name="generator" content="([^"]+)"', response_text, re.IGNORECASE)
            if generator_match:
                generator = generator_match.group(1)
                for cms_name in self.cms_patterns.keys():
                    if cms_name.lower() in generator.lower() and cms_name not in detected_cms:
                        detected_cms.append(cms_name)
            
                   
            headers = str(response.headers).lower()
            if 'x-powered-by' in response.headers:
                powered_by = response.headers['x-powered-by'].lower()
                for cms_name in self.cms_patterns.keys():
                    if cms_name.lower() in powered_by and cms_name not in detected_cms:
                        detected_cms.append(cms_name)
            
                   
            cookies = str(response.cookies).lower()
            cookie_patterns = {
                'wordpress': 'WordPress',
                'joomla': 'Joomla',
                'drupal': 'Drupal',
                'magento': 'Magento',
                'shopify': 'Shopify'
            }
            
            for cookie_name, cms_name in cookie_patterns.items():
                if cookie_name in cookies and cms_name not in detected_cms:
                    detected_cms.append(cms_name)
                    
        except requests.exceptions.RequestException as e:
            return {'url': url, 'cms': [], 'error': str(e), 'status': 'error'}
        except Exception as e:
            return {'url': url, 'cms': [], 'error': str(e), 'status': 'error'}
        
        if detected_cms:
            return {'url': url, 'cms': detected_cms, 'error': None, 'status': 'detected'}
        else:
            return {'url': url, 'cms': [], 'error': None, 'status': 'not_detected'}

def create_results_directory():
           
    if not os.path.exists('results'):
        os.makedirs('results')
        print(f"{Fore.GREEN}[+] Created directory: results/")

def sanitize_filename(filename):
            
            
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
           
    if len(filename) > 100:
        filename = filename[:100]
    return filename.strip()

def save_to_cms_file(cms_name, url, result_text):
           
    sanitized_cms = sanitize_filename(cms_name)
    filename = f"results/{sanitized_cms.lower()}_results.txt"
    
    try:
                
        file_exists = os.path.exists(filename)
        
        with open(filename, 'a', encoding='utf-8') as f:
            if not file_exists:
                f.write(f"{'='*70}\n")
                f.write(f"NEMESIS CMS DETECTOR - {cms_name} Results\n")
                f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*70}\n\n")
            
            f.write(f"URL: {url}\n")
            f.write(f"CMS Detected: {result_text}\n")
            f.write(f"Scan Time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'-'*50}\n\n")
        
        return filename
    except Exception as e:
        print(f"{Fore.RED}[-] Error saving to {filename}: {str(e)}")
        return None

def save_unknown_results(url, result_text):
         
    filename = "results/unknown_cms_results.txt"
    
    try:
        file_exists = os.path.exists(filename)
        
        with open(filename, 'a', encoding='utf-8') as f:
            if not file_exists:
                f.write(f"{'='*70}\n")
                f.write("NEMESIS CMS DETECTOR - Unknown/Not Detected CMS Results\n")
                f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*70}\n\n")
            
            f.write(f"URL: {url}\n")
            f.write(f"Status: {result_text}\n")
            f.write(f"Scan Time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'-'*50}\n\n")
        
        return filename
    except Exception as e:
        print(f"{Fore.RED}[-] Error saving unknown results: {str(e)}")
        return None

def save_error_results(url, error_message):
            
    filename = "results/error_results.txt"
    
    try:
        file_exists = os.path.exists(filename)
        
        with open(filename, 'a', encoding='utf-8') as f:
            if not file_exists:
                f.write(f"{'='*70}\n")
                f.write("NEMESIS CMS DETECTOR - Error Results\n")
                f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"{'='*70}\n\n")
            
            f.write(f"URL: {url}\n")
            f.write(f"Error: {error_message}\n")
            f.write(f"Scan Time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'-'*50}\n\n")
        
        return filename
    except Exception as e:
        print(f"{Fore.RED}[-] Error saving error results: {str(e)}")
        return None

def save_summary_report(results, output_file):
           
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"{'='*70}\n")
            f.write("NEMESIS CMS DETECTOR - SUMMARY REPORT\n")
            f.write(f"{'='*70}\n\n")
            f.write(f"Scan Date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total URLs Scanned: {len(results)}\n")
            f.write(f"Tool Version: 3.0\n")
            f.write(f"{'='*70}\n\n")
            
                   
            stats = defaultdict(int)
            cms_details = defaultdict(list)
            
            for result in results:
                if result['status'] == 'detected':
                    for cms in result['cms']:
                        stats[cms] += 1
                        cms_details[cms].append(result['url'])
                elif result['status'] == 'not_detected':
                    stats['Not Detected'] += 1
                elif result['status'] == 'error':
                    stats['Errors'] += 1
            
            f.write("DETECTION STATISTICS:\n")
            f.write("-" * 50 + "\n")
            total_detected = sum(count for cms, count in stats.items() if cms not in ['Not Detected', 'Errors'])
            
            for category, count in sorted(stats.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / len(results)) * 100
                if category in ['Not Detected', 'Errors']:
                    f.write(f"{category:20} {count:5} ({percentage:.1f}%)\n")
                else:
                    f.write(f"{category:20} {count:5} ({percentage:.1f}%)\n")
            
            f.write(f"\n{'='*70}\n")
            f.write("DETAILED RESULTS BY CMS:\n")
            f.write(f"{'='*70}\n\n")
            
                    
            for cms, urls in sorted(cms_details.items(), key=lambda x: len(x[1]), reverse=True):
                f.write(f"\n{cms} ({len(urls)} sites):\n")
                f.write("-" * 50 + "\n")
                for i, url in enumerate(sorted(urls), 1):
                    f.write(f"{i:3}. {url}\n")
            
                  
            unknown_sites = [r['url'] for r in results if r['status'] == 'not_detected']
            if unknown_sites:
                f.write(f"\n\n{'='*70}\n")
                f.write(f"NOT DETECTED ({len(unknown_sites)} sites):\n")
                f.write(f"{'='*70}\n")
                for i, url in enumerate(sorted(unknown_sites), 1):
                    f.write(f"{i:3}. {url}\n")
            
                    
            error_sites = [r['url'] for r in results if r['status'] == 'error']
            if error_sites:
                f.write(f"\n\n{'='*70}\n")
                f.write(f"ERRORS ({len(error_sites)} sites):\n")
                f.write(f"{'='*70}\n")
                for i, url in enumerate(sorted(error_sites), 1):
                    error_msg = next(r['error'] for r in results if r['url'] == url)
                    f.write(f"{i:3}. {url}\n")
                    f.write(f"     Error: {error_msg}\n")
        
        print(f"{Fore.GREEN}[+] Summary report saved to: {output_file}")
    except Exception as e:
        print(f"{Fore.RED}[-] Error saving summary report: {str(e)}")

def display_banner():
            
    banner = f"""
{Fore.RED}
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║    ███╗   ██╗███████╗███╗   ███╗███████╗███████╗██╗███████╗  ║
║    ████╗  ██║██╔════╝████╗ ████║██╔════╝██╔════╝██║██╔════╝  ║
║    ██╔██╗ ██║█████╗  ██╔████╔██║███████╗███████╗██║███████╗  ║
║    ██║╚██╗██║██╔══╝  ██║╚██╔╝██║╚════██║╚════██║██║╚════██║  ║
║    ██║ ╚████║███████╗██║ ╚═╝ ██║███████║███████║██║███████║  ║
║    ╚═╝  ╚═══╝╚══════╝╚═╝     ╚═╝╚══════╝╚══════╝╚═╝╚══════╝  ║
║                                                              ║
║                   C M S   D E T E C T O R                    ║
║                                                              ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
{Fore.YELLOW}
╔══════════════════════════════════════════════════════════════╗
║                     SECURITY TOOL                            ║
║           For authorized penetration testing only            ║
╚══════════════════════════════════════════════════════════════╝
{Style.RESET_ALL}
"""
    print(banner)

def worker(queue, detector, results, lock, processed_files):
            
    while not queue.empty():
        try:
            url = queue.get_nowait()
        except queue.Empty:
            break
        
               
        result = detector.detect_cms(url)
        
        with lock:
            results.append(result)
            
                   
            if result['status'] == 'detected':
                cms_list = ', '.join(result['cms'])
                print(f"{Fore.CYAN}[{time.strftime('%H:%M:%S')}] {Fore.WHITE}{url[:50]:50} -> {Fore.GREEN}{cms_list}")
                
                       
                for cms in result['cms']:
                    save_to_cms_file(cms, url, cms_list)
                    processed_files.add(f"results/{sanitize_filename(cms).lower()}_results.txt")
                    
            elif result['status'] == 'not_detected':
                print(f"{Fore.CYAN}[{time.strftime('%H:%M:%S')}] {Fore.WHITE}{url[:50]:50} -> {Fore.YELLOW}Not detected")
                save_unknown_results(url, "CMS not detected")
                processed_files.add("results/unknown_cms_results.txt")
                
            elif result['status'] == 'error':
                error_msg = result['error'][:30] + "..." if len(result['error']) > 30 else result['error']
                print(f"{Fore.CYAN}[{time.strftime('%H:%M:%S')}] {Fore.WHITE}{url[:50]:50} -> {Fore.RED}Error: {error_msg}")
                save_error_results(url, result['error'])
                processed_files.add("results/error_results.txt")
        
        queue.task_done()

def main():
    parser = argparse.ArgumentParser(
        description='NEMESIS CMS DETECTOR - Advanced CMS Detection Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s -l domains.txt
  %(prog)s -l domains.txt -t 20 -v
  %(prog)s -l domains.txt --no-summary
        """
    )
    
    parser.add_argument('-l', '--list', required=True, 
                       help='File containing list of domains/URLs')
    parser.add_argument('-t', '--threads', type=int, default=15, 
                       help='Number of threads (default: 15)')
    parser.add_argument('-o', '--output', default='results/nemesis_summary.txt', 
                       help='Summary output file (default: results/nemesis_summary.txt)')
    parser.add_argument('-v', '--verbose', action='store_true', 
                       help='Verbose output with detailed statistics')
    parser.add_argument('--no-summary', action='store_true', 
                       help='Don\'t create summary report')
    parser.add_argument('--timeout', type=int, default=15,
                       help='Request timeout in seconds (default: 15)')
    
    args = parser.parse_args()
    
           
    display_banner()
    
         
    create_results_directory()
    
            
    try:
        with open(args.list, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"{Fore.RED}[-] Error: File '{args.list}' not found!")
        return
    except Exception as e:
        print(f"{Fore.RED}[-] Error reading file: {str(e)}")
        return
    
    if not urls:
        print(f"{Fore.YELLOW}[!] No URLs found in the file!")
        return
    
    print(f"{Fore.CYAN}[*] {Fore.WHITE}Loaded {len(urls)} URLs from {args.list}")
    print(f"{Fore.CYAN}[*] {Fore.WHITE}Using {args.threads} threads")
    print(f"{Fore.CYAN}[*] {Fore.WHITE}Results directory: results/")
    print(f"{Fore.CYAN}[*] {Fore.WHITE}Timeout: {args.timeout} seconds")
    print(f"{Fore.MAGENTA}{'═'*70}")
    
            
    url_queue = queue.Queue()
    for url in urls:
        url_queue.put(url)
    
           
    detector = NemesisCMSDetector()
    detector.session.timeout = args.timeout
    results = []
    processed_files = set()          
    lock = threading.Lock()
    
           
    threads = []
    print(f"{Fore.YELLOW}[*] Starting scan with {min(args.threads, len(urls))} threads...\n")
    
    for i in range(min(args.threads, len(urls))):
        thread = threading.Thread(
            target=worker,
            args=(url_queue, detector, results, lock, processed_files),
            name=f"Nemesis-Worker-{i+1}"
        )
        thread.daemon = True
        thread.start()
        threads.append(thread)
    
           
    start_time = time.time()
    try:
        for thread in threads:
            thread.join()
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}[!] Scan interrupted by user!")
    
    elapsed_time = time.time() - start_time
    
            
    print(f"\n{Fore.MAGENTA}{'═'*70}")
    print(f"{Fore.GREEN}[+] Scan completed in {elapsed_time:.2f} seconds!")
    
            
    if not args.no_summary:
        save_summary_report(results, args.output)
    
            
    print(f"\n{Fore.YELLOW}[+] Files created in 'results/' directory:")
    print(f"{Fore.WHITE}{'─'*50}")
    
           
    created_files = []
    for filename in sorted(processed_files):
        if os.path.exists(filename):
            file_size = os.path.getsize(filename)
            created_files.append((filename, file_size))
            print(f"{Fore.GREEN}✓ {filename:40} ({file_size:6} bytes)")
    
            
    detected_count = sum(1 for r in results if r['status'] == 'detected')
    unknown_count = sum(1 for r in results if r['status'] == 'not_detected')
    error_count = sum(1 for r in results if r['status'] == 'error')
    
    print(f"\n{Fore.CYAN}[+] Detection Statistics:")
    print(f"{Fore.WHITE}{'─'*40}")
    print(f"{Fore.GREEN}✓ Detected:      {detected_count:5} ({(detected_count/len(urls)*100):.1f}%)")
    print(f"{Fore.YELLOW}⚠ Not detected:  {unknown_count:5} ({(unknown_count/len(urls)*100):.1f}%)")
    print(f"{Fore.RED}✗ Errors:        {error_count:5} ({(error_count/len(urls)*100):.1f}%)")
    print(f"{Fore.WHITE}  Total:         {len(urls):5}")
    
          
    if args.verbose or detected_count > 0:
        cms_distribution = defaultdict(int)
        for result in results:
            if result['status'] == 'detected':
                for cms in result['cms']:
                    cms_distribution[cms] += 1
        
        if cms_distribution:
            print(f"\n{Fore.CYAN}[+] CMS Distribution:")
            print(f"{Fore.WHITE}{'─'*40}")
            for cms, count in sorted(cms_distribution.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / detected_count * 100) if detected_count > 0 else 0
                print(f"{Fore.GREEN}{cms:20} {count:5} ({percentage:.1f}%)")
    
    print(f"\n{Fore.MAGENTA}{'═'*70}")
    print(f"{Fore.YELLOW}[!] NEMESIS CMS DETECTOR - Scan completed successfully!")
    print(f"{Fore.MAGENTA}{'═'*70}")

if __name__ == '__main__':
    main()
