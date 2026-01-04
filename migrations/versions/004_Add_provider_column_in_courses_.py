# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from migrate import *
from sqlalchemy import MetaData, Table, Column, String


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    meta = MetaData(bind=migrate_engine)
    account = Table('courses', meta, autoload=True)
    provider_column = Column('provider', String(128))
    provider_column.create(account)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    meta = MetaData(bind=migrate_engine)
    account = Table('courses', meta, autoload=True)
    account.c.provider.drop()
