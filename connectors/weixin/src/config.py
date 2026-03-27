from dataclasses import dataclass


@dataclass(slots=True)
class WeixinConnectorConfig:
    connector_id: str = "weixin-default"
    session_dir: str = ".local/weixin-session"
    media_cache_dir: str = ".local/weixin-media-cache"
    interactive_login: bool = True
