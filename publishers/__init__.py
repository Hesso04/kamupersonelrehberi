"""
Kamu Personel Rehberi - Yayın ve Dağıtım Modülü
Not: Alt modüller (örn. publishers.meta_helper) gereksiz bağımlılıkları (qrcode vb.)
tetiklememesi için tembel (lazy) olarak içe aktarılır.
"""

__all__ = ["BasePublisher", "TelegramPublisher", "PublisherManager", "MetaHelper", "YouTubeShortsPublisher"]


def __getattr__(name: str):
    if name == "BasePublisher":
        from .base import BasePublisher
        return BasePublisher
    if name == "TelegramPublisher":
        from .telegram import TelegramPublisher
        return TelegramPublisher
    if name == "PublisherManager":
        from .manager import PublisherManager
        return PublisherManager
    if name == "MetaHelper":
        from .meta_helper import MetaHelper
        return MetaHelper
    if name == "YouTubeShortsPublisher":
        from .youtube import YouTubeShortsPublisher
        return YouTubeShortsPublisher
    raise AttributeError(f"module 'publishers' has no attribute {name!r}")
