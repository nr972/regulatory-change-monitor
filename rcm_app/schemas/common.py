from enum import Enum

from pydantic import BaseModel


class SourceType(str, Enum):
    rss = "rss"
    api = "api"
    web_scrape = "web_scrape"


class Jurisdiction(str, Enum):
    us_federal = "us_federal"
    us_ca = "us_ca"
    us_ny = "us_ny"
    eu = "eu"
    uk = "uk"


class DisplayMode(str, Enum):
    multi_dimensional = "multi_dimensional"
    simple = "simple"
    traffic_light = "traffic_light"


class TrafficLight(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class PaginatedResponse(BaseModel):
    items: list = []
    total: int = 0
    page: int = 1
    page_size: int = 20
