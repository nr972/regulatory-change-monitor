from rcm_app.scrapers.rss import RssScraper
from rcm_app.scrapers.federal_register import FederalRegisterScraper
from rcm_app.scrapers.eurlex import EurLexScraper
from rcm_app.scrapers.uk_legislation import UKLegislationScraper
from rcm_app.scrapers.state_ca import CaliforniaScraper
from rcm_app.scrapers.state_ny import NewYorkScraper
from rcm_app.scrapers.web_generic import WebGenericScraper

SCRAPER_REGISTRY: dict[str, type] = {
    "rss": RssScraper,
    "federal_register": FederalRegisterScraper,
    "eurlex": EurLexScraper,
    "uk_legislation": UKLegislationScraper,
    "state_ca": CaliforniaScraper,
    "state_ny": NewYorkScraper,
    "web_generic": WebGenericScraper,
}


def get_scraper(scraper_key: str):
    """Get a scraper class by its registry key."""
    scraper_cls = SCRAPER_REGISTRY.get(scraper_key)
    if scraper_cls is None:
        raise ValueError(f"Unknown scraper key: {scraper_key}")
    return scraper_cls()
