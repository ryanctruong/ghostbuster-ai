import psycopg
from psycopg.rows import dict_row

import config

def connect():
    return psycopg.connect(config.DATABASE_URL, connect_timeout=15, row_factory=dict_row)
