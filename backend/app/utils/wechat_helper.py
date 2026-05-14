"""
WeChat API Helper
Provides utility functions for WeChat integration
"""
from typing import Optional, Dict, Any
import hashlib
import time


class WeChatHelper:
    """Helper class for WeChat API operations"""

    def __init__(self, app_id: str = "", app_secret: str = ""):
        """
        Initialize WeChat helper

        Args:
            app_id: WeChat app ID
            app_secret: WeChat app secret
        """
        self.app_id = app_id
        self.app_secret = app_secret
        self.access_token = None
        self.token_expires_at = 0

    def get_access_token(self) -> Optional[str]:
        """
        Get WeChat access token (mock implementation)
        In production, this should make real API calls

        Returns:
            Access token string or None
        """
        # Mock implementation - return a dummy token
        current_time = time.time()
        if self.access_token and current_time < self.token_expires_at:
            return self.access_token

        # Generate mock token
        self.access_token = f"MOCK_WECHAT_TOKEN_{int(current_time)}"
        self.token_expires_at = current_time + 7200  # 2 hours

        return self.access_token

    def send_template_message(
        self,
        openid: str,
        template_id: str,
        data: Dict[str, Any],
        url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send WeChat template message (mock implementation)

        Args:
            openid: User's OpenID
            template_id: Template ID
            data: Template data
            url: Jump URL (optional)

        Returns:
            Response dict with success status
        """
        # Mock implementation
        return {
            "success": True,
            "message_id": f"MSG_{int(time.time())}",
            "openid": openid
        }

    def add_customer_tag(self, openid: str, tag_id: int) -> bool:
        """
        Add tag to customer (mock implementation)

        Args:
            openid: User's OpenID
            tag_id: Tag ID

        Returns:
            Success status
        """
        # Mock implementation
        return True

    def get_user_info(self, openid: str) -> Optional[Dict[str, Any]]:
        """
        Get user info from WeChat (mock implementation)

        Args:
            openid: User's OpenID

        Returns:
            User info dict or None
        """
        # Mock implementation
        return {
            "openid": openid,
            "nickname": f"User_{openid[:8]}",
            "avatar": f"https://mock.wechat.com/avatar/{openid}.jpg",
            "subscribe": True,
            "subscribe_time": int(time.time())
        }

    @staticmethod
    def verify_signature(signature: str, timestamp: str, nonce: str, token: str) -> bool:
        """
        Verify WeChat server signature

        Args:
            signature: WeChat signature
            timestamp: Timestamp
            nonce: Random string
            token: Server token

        Returns:
            Verification result
        """
        # Sort parameters
        tmp_list = [token, timestamp, nonce]
        tmp_list.sort()
        tmp_str = "".join(tmp_list)

        # SHA1 hash
        hash_obj = hashlib.sha1(tmp_str.encode('utf-8'))
        hash_str = hash_obj.hexdigest()

        return hash_str == signature


# Global WeChat helper instance
wechat_helper = WeChatHelper()
