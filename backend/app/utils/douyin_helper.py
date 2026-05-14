"""
Douyin (TikTok) API Helper
Provides utility functions for Douyin integration
"""
from typing import Optional, Dict, Any, List
import time
import hmac
import hashlib
import json


class DouyinHelper:
    """Helper class for Douyin API operations"""

    def __init__(self, client_key: str = "", client_secret: str = ""):
        """
        Initialize Douyin helper

        Args:
            client_key: Douyin client key
            client_secret: Douyin client secret
        """
        self.client_key = client_key
        self.client_secret = client_secret
        self.access_token_cache = {}

    def get_access_token(self, open_id: str) -> Optional[str]:
        """
        Get Douyin access token (mock implementation)

        Args:
            open_id: User's open ID

        Returns:
            Access token or None
        """
        # Mock implementation
        current_time = time.time()

        if open_id in self.access_token_cache:
            token_data = self.access_token_cache[open_id]
            if current_time < token_data['expires_at']:
                return token_data['token']

        # Generate mock token
        mock_token = f"MOCK_DY_TOKEN_{open_id}_{int(current_time)}"
        self.access_token_cache[open_id] = {
            'token': mock_token,
            'expires_at': current_time + 86400  # 24 hours
        }

        return mock_token

    def send_message(
        self,
        open_id: str,
        to_user_id: str,
        message_type: str,
        content: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Send message to user (mock implementation)

        Args:
            open_id: Sender's open ID
            to_user_id: Recipient's user ID
            message_type: Message type (text, image, video, etc.)
            content: Message content

        Returns:
            Response dict
        """
        # Mock implementation
        return {
            "success": True,
            "message_id": f"MSG_{int(time.time())}_{to_user_id}",
            "create_time": int(time.time())
        }

    def get_user_info(self, open_id: str, access_token: str) -> Optional[Dict[str, Any]]:
        """
        Get user info from Douyin (mock implementation)

        Args:
            open_id: User's open ID
            access_token: Access token

        Returns:
            User info dict or None
        """
        # Mock implementation
        return {
            "open_id": open_id,
            "nickname": f"抖音用户_{open_id[:8]}",
            "avatar": f"https://mock.douyin.com/avatar/{open_id}.jpg",
            "gender": 0,
            "city": "北京",
            "province": "北京",
            "country": "中国"
        }

    def get_follower_count(self, open_id: str, access_token: str) -> int:
        """
        Get follower count (mock implementation)

        Args:
            open_id: User's open ID
            access_token: Access token

        Returns:
            Follower count
        """
        # Mock implementation - return random count
        return hash(open_id) % 100000

    def get_video_list(
        self,
        open_id: str,
        access_token: str,
        cursor: int = 0,
        count: int = 10
    ) -> Dict[str, Any]:
        """
        Get user's video list (mock implementation)

        Args:
            open_id: User's open ID
            access_token: Access token
            cursor: Pagination cursor
            count: Number of videos to fetch

        Returns:
            Video list response
        """
        # Mock implementation
        return {
            "has_more": False,
            "cursor": cursor + count,
            "list": [
                {
                    "item_id": f"VIDEO_{i}_{open_id}",
                    "title": f"视频标题 {i}",
                    "cover": f"https://mock.douyin.com/cover/{i}.jpg",
                    "share_url": f"https://www.douyin.com/video/{i}",
                    "create_time": int(time.time()) - i * 86400,
                    "statistics": {
                        "digg_count": hash(f"{open_id}{i}") % 10000,
                        "comment_count": hash(f"{open_id}{i}") % 1000,
                        "share_count": hash(f"{open_id}{i}") % 500
                    }
                }
                for i in range(cursor, cursor + count)
            ]
        }

    def create_webhook_signature(self, body: str, timestamp: str) -> str:
        """
        Create webhook signature for verification

        Args:
            body: Request body
            timestamp: Request timestamp

        Returns:
            HMAC signature
        """
        message = f"{timestamp}{body}".encode('utf-8')
        signature = hmac.new(
            self.client_secret.encode('utf-8'),
            message,
            hashlib.sha256
        ).hexdigest()
        return signature

    def verify_webhook_signature(
        self,
        signature: str,
        body: str,
        timestamp: str
    ) -> bool:
        """
        Verify webhook signature

        Args:
            signature: Received signature
            body: Request body
            timestamp: Request timestamp

        Returns:
            Verification result
        """
        expected_signature = self.create_webhook_signature(body, timestamp)
        return hmac.compare_digest(signature, expected_signature)

    @staticmethod
    def parse_webhook_event(body: str) -> Optional[Dict[str, Any]]:
        """
        Parse webhook event data

        Args:
            body: Request body JSON string

        Returns:
            Parsed event dict or None
        """
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            return None


# Global Douyin helper instance
douyin_helper = DouyinHelper()
