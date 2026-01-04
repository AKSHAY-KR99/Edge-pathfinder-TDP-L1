# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from migrate import ForeignKeyConstraint, ChangesetDefaultClause
from sqlalchemy import MetaData, Table


def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    job = Table('job', metadata, autoload=True)
    account = Table('account', metadata, autoload=True)

    ForeignKeyConstraint([job.c.account_id], [account.c.id]).create()


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    job = Table('job', metadata, autoload=True)
    account = Table('account', metadata, autoload=True)

    ForeignKeyConstraint([job.c.account_id], [account.c.id]).drop()
