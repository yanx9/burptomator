"""
Scope Management Module for Burptomator

Handles adding and managing scan scope in Burp Suite Professional
using the official Burp Suite API.
"""

import logging
import requests
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse
from config import Config

logger = logging.getLogger(__name__)


class ScopeManager:
    """Manages scan scope configuration in Burp Suite"""
    
    def __init__(self, config: Config):
        self.config = config
        self.api_url = config.burp.official_api_url
        self.session = requests.Session()
        
        # Set up API key if available
        if config.burp.api_key:
            self.session.headers.update({
                'Authorization': f'Bearer {config.burp.api_key}'
            })
    
    def add_url_to_scope(self, url: str, include: bool = True) -> bool:
        """
        Add a single URL to the Burp Suite scope
        
        Args:
            url: The URL to add to scope
            include: True to include in scope, False to exclude
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            parsed_url = urlparse(url)
            
            # Create scope item
            scope_item = {
                "enabled": True,
                "file": "^/.*",
                "host": f"^{parsed_url.hostname.replace('.', '\\.')}$",
                "port": f"^{parsed_url.port or (443 if parsed_url.scheme == 'https' else 80)}$",
                "protocol": parsed_url.scheme
            }
            
            scope_type = "include" if include else "exclude"
            endpoint = f"{self.api_url}/scope/{scope_type}"
            
            response = self.session.put(endpoint, json=scope_item)
            
            if response.status_code == 200:
                logger.info(f"Successfully added {url} to {scope_type} scope")
                return True
            else:
                logger.error(f"Failed to add {url} to scope. Status: {response.status_code}, Response: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error adding {url} to scope: {str(e)}")
            return False
    
    def add_urls_to_scope(self, urls: List[str], include: bool = True) -> Dict[str, bool]:
        """
        Add multiple URLs to the Burp Suite scope
        
        Args:
            urls: List of URLs to add to scope
            include: True to include in scope, False to exclude
            
        Returns:
            Dict[str, bool]: Dictionary mapping URLs to success status
        """
        results = {}
        
        for url in urls:
            logger.info(f"Adding {url} to scope...")
            success = self.add_url_to_scope(url, include)
            results[url] = success
            
        return results
    
    def get_scope(self) -> Dict[str, Any]:
        """
        Retrieve current scope configuration from Burp Suite
        
        Returns:
            Dict containing current scope configuration
        """
        try:
            endpoint = f"{self.api_url}/scope"
            response = self.session.get(endpoint)
            
            if response.status_code == 200:
                scope_data = response.json()
                logger.info("Successfully retrieved scope configuration")
                return scope_data
            else:
                logger.error(f"Failed to retrieve scope. Status: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"Error retrieving scope: {str(e)}")
            return {}
    
    def clear_scope(self) -> bool:
        """
        Clear all items from the current scope
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Get current scope
            current_scope = self.get_scope()
            
            if not current_scope:
                logger.warning("Could not retrieve current scope for clearing")
                return False
            
            # Clear include scope
            if "include" in current_scope:
                endpoint = f"{self.api_url}/scope/include"
                response = self.session.delete(endpoint)
                
                if response.status_code != 200:
                    logger.error(f"Failed to clear include scope. Status: {response.status_code}")
                    return False
            
            # Clear exclude scope
            if "exclude" in current_scope:
                endpoint = f"{self.api_url}/scope/exclude"
                response = self.session.delete(endpoint)
                
                if response.status_code != 200:
                    logger.error(f"Failed to clear exclude scope. Status: {response.status_code}")
                    return False
            
            logger.info("Successfully cleared scope")
            return True
            
        except Exception as e:
            logger.error(f"Error clearing scope: {str(e)}")
            return False
    
    def validate_url(self, url: str) -> bool:
        """
        Validate that a URL is properly formatted
        
        Args:
            url: URL to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        try:
            parsed = urlparse(url)
            return bool(parsed.scheme and parsed.netloc)
        except Exception:
            return False
    
    def filter_valid_urls(self, urls: List[str]) -> List[str]:
        """
        Filter out invalid URLs from a list
        
        Args:
            urls: List of URLs to filter
            
        Returns:
            List of valid URLs
        """
        valid_urls = []
        
        for url in urls:
            if self.validate_url(url):
                valid_urls.append(url)
            else:
                logger.warning(f"Skipping invalid URL: {url}")
        
        return valid_urls
    
    def setup_scope_for_scan(self, target_urls: List[str]) -> bool:
        """
        Set up scope for a scanning session by clearing existing scope
        and adding target URLs
        
        Args:
            target_urls: List of target URLs to scan
            
        Returns:
            bool: True if scope setup was successful, False otherwise
        """
        logger.info("Setting up scope for scanning session...")
        
        # Filter valid URLs
        valid_urls = self.filter_valid_urls(target_urls)
        
        if not valid_urls:
            logger.error("No valid URLs provided for scope setup")
            return False
        
        # Clear existing scope
        if not self.clear_scope():
            logger.warning("Failed to clear existing scope, continuing anyway...")
        
        # Add target URLs to scope
        results = self.add_urls_to_scope(valid_urls, include=True)
        
        # Check if all URLs were added successfully
        successful_count = sum(1 for success in results.values() if success)
        total_count = len(valid_urls)
        
        logger.info(f"Added {successful_count}/{total_count} URLs to scope successfully")
        
        if successful_count == 0:
            logger.error("Failed to add any URLs to scope")
            return False
        elif successful_count < total_count:
            logger.warning(f"Only {successful_count}/{total_count} URLs were added to scope")
        
        return True
    
    def add_common_exclusions(self) -> bool:
        """
        Add common file extensions and paths to exclude scope
        to reduce noise during scanning
        
        Returns:
            bool: True if exclusions were added successfully
        """
        common_exclusions = [
            # Static files
            {"file": r"^.*\.(css|js|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf)(\?.*)?$", "enabled": True},
            # Common paths to exclude
            {"file": r"^/favicon\.ico$", "enabled": True},
            {"file": r"^/robots\.txt$", "enabled": True},
            {"file": r"^/sitemap\.xml$", "enabled": True},
            {"file": r"^.*\.(pdf|doc|docx|xls|xlsx|zip|rar|7z)(\?.*)?$", "enabled": True},
        ]
        
        success_count = 0
        
        for exclusion in common_exclusions:
            try:
                endpoint = f"{self.api_url}/scope/exclude"
                response = self.session.put(endpoint, json=exclusion)
                
                if response.status_code == 200:
                    success_count += 1
                    logger.debug(f"Added exclusion: {exclusion['file']}")
                else:
                    logger.warning(f"Failed to add exclusion: {exclusion['file']}")
                    
            except Exception as e:
                logger.error(f"Error adding exclusion {exclusion['file']}: {str(e)}")
        
        logger.info(f"Added {success_count}/{len(common_exclusions)} common exclusions")
        return success_count > 0