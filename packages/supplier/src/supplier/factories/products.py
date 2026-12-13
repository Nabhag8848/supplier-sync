import random
from datetime import UTC, datetime
from decimal import Decimal

from polyfactory import Use
from polyfactory.decorators import post_generated
from polyfactory.factories.pydantic_factory import ModelFactory

from supplier.enums import ProductAvailability, ProductCategory
from supplier.factories._faker import faker
from supplier.models import SupplierProduct


class SupplierProductFactory(ModelFactory[SupplierProduct]):
    __random_seed__ = 42
    __allow_none_optionals__ = False

    id = Use(lambda: faker.bothify(text="ext-????-####"))
    name = Use(lambda: faker.catch_phrase())
    category = Use(lambda: random.choice(list(ProductCategory)))
    price = Use(
        lambda: Decimal(
            faker.pydecimal(left_digits=3, right_digits=2, positive=True)
        )
    )
    availability = Use(lambda: random.choice(list(ProductAvailability)))
    created_at = Use(
        lambda: faker.date_time_between(
            start_date="-60d", end_date="-1d", tzinfo=UTC
        )
    )

    @post_generated
    @classmethod
    def updated_at(cls, created_at: datetime) -> datetime:
        return faker.date_time_between(
            start_date=created_at, end_date="now", tzinfo=UTC
        )