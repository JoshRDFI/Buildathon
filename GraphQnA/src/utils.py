from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any, Dict, List, Optional


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename for safe storage."""
    # Remove or replace unsafe characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Limit length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:255-len(ext)] + ext
    return filename


def generate_id(text: str, prefix: str = "id") -> str:
    """Generate a unique ID from text content."""
    hash_obj = hashlib.md5(text.encode('utf-8'))
    return f"{prefix}:{hash_obj.hexdigest()[:8]}"


def clean_text(text: str) -> str:
    """Clean and normalize text content."""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove control characters
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 120) -> List[str]:
    """Split text into overlapping chunks."""
    if not text.strip():
        return []
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        
        # Try to break at sentence boundary
        if end < len(text):
            # Look for sentence endings
            sentence_end = max(
                chunk.rfind('. '),
                chunk.rfind('! '),
                chunk.rfind('? '),
                chunk.rfind('\n\n')
            )
            if sentence_end > chunk_size // 2:
                chunk = chunk[:sentence_end + 1]
                end = start + len(chunk)
        
        chunks.append(chunk.strip())
        start = end - overlap
    
    return [chunk for chunk in chunks if chunk]


def extract_metadata(text: str) -> Dict[str, Any]:
    """Extract basic metadata from text."""
    words = text.split()
    sentences = text.split('.')
    
    return {
        'word_count': len(words),
        'sentence_count': len([s for s in sentences if s.strip()]),
        'char_count': len(text),
        'avg_sentence_length': len(words) / max(len([s for s in sentences if s.strip()]), 1),
    }


def validate_url(url: str) -> bool:
    """Validate if a string is a proper URL."""
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return bool(url_pattern.match(url))


def safe_json_dumps(obj: Any) -> str:
    """Safely serialize object to JSON string."""
    try:
        return json.dumps(obj, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return json.dumps(str(obj), ensure_ascii=False)


def safe_json_loads(s: str) -> Any:
    """Safely deserialize JSON string."""
    try:
        return json.loads(s)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None


def get_file_extension(filepath: str) -> str:
    """Get file extension from filepath."""
    return os.path.splitext(filepath)[1].lower()


def is_text_file(filepath: str) -> bool:
    """Check if file is likely a text file."""
    text_extensions = {'.txt', '.md', '.rst', '.py', '.js', '.html', '.css', '.json', '.xml', '.csv'}
    return get_file_extension(filepath) in text_extensions


def estimate_tokens(text: str) -> int:
    """Rough estimate of token count (for OpenAI models)."""
    # Rough approximation: 1 token ≈ 4 characters for English text
    return len(text) // 4


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format."""
    if size_bytes == 0:
        return "0B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f}{size_names[i]}"


def create_sample_data() -> Dict[str, str]:
    """Create sample text data for testing."""
    return {
        "authentication.txt": """
Authentication is the process of verifying the identity of a user or system. 
It is a fundamental component of security systems and is used to control access to resources.

There are several types of authentication methods:
1. Password-based authentication
2. Multi-factor authentication (MFA)
3. Biometric authentication
4. Token-based authentication

OAuth 2.0 is a popular authorization framework that enables applications to obtain limited access to user accounts on an HTTP service. 
It works by delegating user authentication to the service that hosts the user account, and authorizing third-party applications to access the user account.

JWT (JSON Web Tokens) are commonly used in OAuth 2.0 flows to represent claims securely between two parties. 
They are self-contained and include all necessary information about the user.
        """,
        
        "api_security.txt": """
API Security is crucial for protecting web services and applications. 
Modern APIs face various security challenges including unauthorized access, data breaches, and malicious attacks.

Key security measures for APIs include:
- Authentication and Authorization
- Rate Limiting
- Input Validation
- Encryption (HTTPS/TLS)
- API Key Management

OAuth 2.0 provides a secure way to handle API authentication by using access tokens instead of sharing credentials. 
The OAuth 2.0 flow involves multiple parties: the resource owner (user), the client application, the authorization server, and the resource server.

JWT tokens are often used in API security to carry user identity and permissions. 
They are signed to prevent tampering and can be verified without contacting the authorization server.
        """,
        
        "database_security.txt": """
Database security involves protecting database systems from unauthorized access, data corruption, and other security threats.

Common database security measures include:
- User authentication and authorization
- Data encryption (at rest and in transit)
- Regular security audits
- Backup and recovery procedures
- Network security

SQL injection is a common attack vector where malicious SQL code is inserted into database queries. 
Prevention methods include using parameterized queries, input validation, and proper error handling.

Access control in databases is typically implemented through user roles and permissions. 
Users are assigned specific roles that determine what data they can read, write, or modify.
        """
    }
