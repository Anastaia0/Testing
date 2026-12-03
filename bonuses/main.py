from os import getenv

from bonuses.api import create_app
from bonuses.orders import HttpOrderClient
from bonuses.service import BonusService
from bonuses.storage import Database


database = Database(getenv("BONUS_DB", "bonuses.sqlite3"))
database.initialize()
orders = HttpOrderClient(getenv("ORDER_SERVICE_URL", "http://127.0.0.1:8001"))
app = create_app(BonusService(database, orders))
