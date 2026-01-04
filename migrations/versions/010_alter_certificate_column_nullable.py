from sqlalchemy import *
from migrate import *

from migrate import ForeignKeyConstraint
from sqlalchemy import MetaData, Table

def upgrade(migrate_engine):
    # Upgrade operations go here. Don't create your own engine; bind
    # migrate_engine to your metadata
    metadata = MetaData(bind=migrate_engine)

    certificate_master = Table('certificate_master', metadata, autoload=True)
    certificate_master.c.issued_by.alter(nullable=True)
    certificate_master.c.certification_url.alter(nullable=True)


def downgrade(migrate_engine):
    # Operations to reverse the above upgrade go here.
    metadata = MetaData(bind=migrate_engine)

    certificate_master = Table('certificate_master', metadata, autoload=True)
    certificate_master.c.issued_by.alter(nullable=True)
    certificate_master.c.certification_url.alter(nullable=True)
