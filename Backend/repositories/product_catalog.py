"""Product catalog repository — abstract seam for future Shopify integration."""

from typing import Any, Protocol


class ProductCatalogRepository(Protocol):
    """Abstract access to store inventory for styling recommendations."""

    async def get_available_products(self) -> list[dict[str, Any]]:
        """Return available products with name, price, and description fields."""
        ...


class MockProductCatalogRepository:
    """Static Indo-Western catalog for development until Shopify is connected."""

    async def get_available_products(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "Midnight Velvet Sherwani",
                "price": "₹48,500",
                "description": (
                    "Hand-finished midnight velvet sherwani with tonal zardozi embroidery "
                    "and a sculpted Indo-Western silhouette for ceremonial evenings."
                ),
            },
            {
                "name": "Onyx Silk Kurta Set",
                "price": "₹22,900",
                "description": (
                    "Onyx raw silk kurta with structural draping, paired with tailored "
                    "churidar and a lightweight dupatta in deep charcoal."
                ),
            },
            {
                "name": "Aurum Brocade Lehenga",
                "price": "₹67,000",
                "description": (
                    "Gold-thread brocade lehenga with architectural pleating and a "
                    "bespoke choli cut for refined Indo-Western bridal receptions."
                ),
            },
            {
                "name": "Kashmir Cashmere Bandhgala",
                "price": "₹39,800",
                "description": (
                    "Fine Kashmir cashmere bandhgala with minimalist sartorial tailoring, "
                    "ideal for winter weddings and black-tie couture events."
                ),
            },
        ]
