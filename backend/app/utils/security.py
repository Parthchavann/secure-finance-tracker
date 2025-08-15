import re
import secrets
import hashlib
from typing import Optional, List
from fastapi import Request, HTTPException, status
from sqlalchemy.orm import Session


class SecurityValidator:
    """Security validation utilities."""
    
    @staticmethod
    def validate_input_length(value: str, max_length: int = 1000) -> str:
        """Validate input length to prevent buffer overflow attacks."""
        if len(value) > max_length:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Input too long. Maximum length is {max_length} characters."
            )
        return value
    
    @staticmethod
    def sanitize_sql_input(value: str) -> str:
        """Basic SQL injection prevention."""
        dangerous_chars = ["'", '"', ';', '--', '/*', '*/', 'xp_', 'sp_']
        for char in dangerous_chars:
            if char.lower() in value.lower():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid characters detected in input."
                )
        return value
    
    @staticmethod
    def validate_file_type(filename: str, allowed_types: List[str]) -> bool:
        """Validate file type based on extension."""
        if not filename:
            return False
        
        extension = filename.lower().split('.')[-1]
        return extension in [t.lower() for t in allowed_types]
    
    @staticmethod
    def generate_secure_token(length: int = 32) -> str:
        """Generate a cryptographically secure random token."""
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def validate_phone_number(phone: str) -> bool:
        """Validate phone number format."""
        # Basic regex for international phone numbers
        pattern = r'^\+?1?\d{9,15}$'
        return bool(re.match(pattern, re.sub(r'[\s\-\(\)]', '', phone)))
    
    @staticmethod
    def hash_sensitive_data(data: str) -> str:
        """Hash sensitive data for logging/storage."""
        return hashlib.sha256(data.encode()).hexdigest()[:8]


class RateLimiter:
    """Simple in-memory rate limiter."""
    
    def __init__(self):
        self.requests = {}
    
    def is_rate_limited(self, key: str, max_requests: int, window_seconds: int) -> bool:
        """Check if a key is rate limited."""
        import time
        
        current_time = time.time()
        window_start = current_time - window_seconds
        
        if key not in self.requests:
            self.requests[key] = []
        
        # Clean old requests
        self.requests[key] = [
            req_time for req_time in self.requests[key] 
            if req_time > window_start
        ]
        
        # Check if limit exceeded
        if len(self.requests[key]) >= max_requests:
            return True
        
        # Add current request
        self.requests[key].append(current_time)
        return False


def get_client_ip(request: Request) -> str:
    """Get client IP address from request."""
    forwarded = request.headers.get('X-Forwarded-For')
    if forwarded:
        return forwarded.split(',')[0].strip()
    
    real_ip = request.headers.get('X-Real-IP')
    if real_ip:
        return real_ip
    
    return request.client.host if request.client else 'unknown'


def validate_api_key(api_key: Optional[str]) -> bool:
    """Validate API key format (if implementing API key authentication)."""
    if not api_key:
        return False
    
    # API key should be 32+ characters and contain only alphanumeric chars
    if len(api_key) < 32 or not api_key.isalnum():
        return False
    
    return True


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent directory traversal."""
    # Remove directory separators and null bytes
    filename = filename.replace('/', '').replace('\\', '').replace('\0', '')
    
    # Remove potentially dangerous characters
    dangerous_chars = ['<', '>', ':', '"', '|', '?', '*']
    for char in dangerous_chars:
        filename = filename.replace(char, '')
    
    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:250] + ('.' + ext if ext else '')
    
    return filename


class CSRFProtection:
    """CSRF protection utilities."""
    
    @staticmethod
    def generate_csrf_token() -> str:
        """Generate CSRF token."""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def validate_csrf_token(token: str, session_token: str) -> bool:
        """Validate CSRF token."""
        return secrets.compare_digest(token, session_token)


def mask_sensitive_data(data: str, mask_char: str = '*', visible_chars: int = 4) -> str:
    """Mask sensitive data for logging."""
    if len(data) <= visible_chars:
        return mask_char * len(data)
    
    return data[:visible_chars] + mask_char * (len(data) - visible_chars)


def validate_json_size(data: dict, max_size_kb: int = 100) -> bool:
    """Validate JSON payload size."""
    import json
    
    json_str = json.dumps(data)
    size_kb = len(json_str.encode('utf-8')) / 1024
    
    return size_kb <= max_size_kb