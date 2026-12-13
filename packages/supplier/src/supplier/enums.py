from enum import StrEnum


class ProductCategory(StrEnum):
    """Matches PostgreSQL `supplier_sync.product_category`."""

    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    HOME_AND_GARDEN = "home_and_garden"
    SPORTS_AND_OUTDOORS = "sports_and_outdoors"
    BOOKS_AND_MEDIA = "books_and_media"
    HEALTH_AND_BEAUTY = "health_and_beauty"
    TOYS_AND_GAMES = "toys_and_games"
    FOOD_AND_GROCERY = "food_and_grocery"
    OTHER = "other"


class ProductAvailability(StrEnum):
    """Matches PostgreSQL `supplier_sync.product_availability`."""

    IN_STOCK = "in_stock"
    OUT_OF_STOCK = "out_of_stock"
    AVAILABLE = "available"