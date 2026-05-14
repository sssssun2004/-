"""
Unified ID Generator for all modules
Generates unique IDs with prefixes for different entity types
"""
import uuid
from datetime import datetime


def generate_id(prefix: str) -> str:
    """
    Generate a unique ID with prefix

    Args:
        prefix: Entity type prefix (e.g., 'CUST', 'NFC', 'DH', 'EMP', 'DY')

    Returns:
        Unique ID string (e.g., 'CUST_20260228_abc123')
    """
    timestamp = datetime.now().strftime("%Y%m%d")
    unique_part = uuid.uuid4().hex[:8]
    return f"{prefix}_{timestamp}_{unique_part}"


def generate_customer_id() -> str:
    """Generate WeChat customer ID"""
    return generate_id("CUST")


def generate_campaign_id() -> str:
    """Generate marketing campaign ID"""
    return generate_id("CAMP")


def generate_nfc_device_id() -> str:
    """Generate NFC device ID"""
    return generate_id("NFC")


def generate_digital_human_id() -> str:
    """Generate digital human ID"""
    return generate_id("DH")


def generate_ai_employee_id() -> str:
    """Generate AI employee ID"""
    return generate_id("EMP")


def generate_douyin_account_id() -> str:
    """Generate Douyin account ID"""
    return generate_id("DY")


def generate_session_id() -> str:
    """Generate conversation/session ID"""
    return generate_id("SES")


def generate_task_id() -> str:
    """Generate task ID"""
    return generate_id("TASK")
